"""The survey figures: the codebase drawn by layer, from the store alone.

Five figures share one reading of the store. The layer plan orders the rows:
the order the survey recorded with `record_layer_order`, or, with none
recorded, an order computed from which side of each boundary owns what is
shared. Each figure is a `Diagram` model whose nodes and edges name the
records they draw, so the read-back recomputes it and counts what was drawn;
its drawer lays it out as one inline SVG with tokens for colour and no script.
`site.js` adds selection over the `data-sub` attributes the drawers print,
and every figure reads without it.

- `boundary-matrix` (Boundaries): subsystem by subsystem, a filled square
  where two share a boundary.
- `file-squares` (Files): one square per file the survey means to read.
- `finding-dots` (Findings): one dot per finding, open above the line.
- `layer-map` (Architecture): each layer a row of tiles sized by files, what
  comes into and goes out of each layer beside it.
- `hubs-and-bundles` (Overview): the layer rows again, the busiest subsystems
  drawn once as rails and the other boundaries between layers bundled.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from html import escape
from typing import Any

from .db import (
    outside_survey_seams,
    outside_survey_subsystems,
    row,
    rows,
    survey_filter,
    table_exists,
)
from .diagrams import _n, _wrap, svg_root, svg_text
from .page import Diagram, DiagramEdge, DiagramNode, Inlines, LedgerRow, Whole
from .slugs import subsystem_page
from .vocabulary import labels

KIND_MATRIX = "boundary-matrix"
KIND_SQUARES = "file-squares"
KIND_DOTS = "finding-dots"
KIND_LAYER_MAP = "layer-map"
KIND_HUBS = "hubs-and-bundles"
#: The figures whose marks carry no words of their own: a square, a dot or a
#: cell is named by its link and its title, and the account says it in words.
UNWORDED_KINDS = (KIND_MATRIX, KIND_SQUARES, KIND_DOTS)

SEVERITIES = ("CRITICAL", "HIGH", "MEDIUM", "LOW")
_SEVERITY_LABELS = labels("severity")
_REPAIRED = ("fixed-pending-verification", "verified-fixed")
_NO_LAYER = ""


# ---------------------------------------------------------------------------
# The layer plan.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LayerPlan:
    """The layers top first, each with its display name and subsystems, and how the order was set."""

    layers: tuple[tuple[str, str], ...]
    members: dict[str, tuple[str, ...]]
    names: dict[str, str]
    labels: dict[str, str]
    recorded: bool
    principle: str
    # One or two sentences for the page: how the rows are ordered, as a fact about the survey.
    note: str

    def order(self) -> list[str]:
        return [sid for layer, _name in self.layers for sid in self.members.get(layer, ())]

    def layer_of(self) -> dict[str, str]:
        return {sid: layer for layer, ids in self.members.items() for sid in ids}

    def display(self, layer: str) -> str:
        return dict(self.layers).get(layer, layer)

    def label(self, sid: str) -> str:
        return self.labels.get(sid) or self.names.get(sid, sid)


def _display(layer: str) -> str:
    return "No layer recorded" if layer == _NO_LAYER else layer[:1].upper() + layer[1:]


def _recorded_order(conn: sqlite3.Connection) -> dict[str, Any] | None:
    if not table_exists(conn, "layer_orders"):
        return None
    latest = row(conn, "SELECT principle, layers, labels, ref_sha FROM layer_orders ORDER BY id DESC LIMIT 1")
    if latest is None:
        return None
    try:
        return {
            "principle": str(latest["principle"]),
            "layers": [(str(x["layer"]), str(x["name"])) for x in json.loads(latest["layers"])],
            "labels": {str(x["subsystem_id"]): str(x["label"]) for x in json.loads(latest["labels"])},
            "ref_sha": str(latest["ref_sha"] or ""),
        }
    except (ValueError, TypeError, KeyError):
        return None


def surveyed_seams(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """The seams inside the survey, in ID order, between two recorded subsystems."""

    if not table_exists(conn, "seams"):
        return []
    outside = set(outside_survey_seams(conn))
    known = {str(r["id"]) for r in rows(conn, "SELECT id FROM subsystems")}
    return [
        s
        for s in rows(conn, "SELECT id, party_a, party_b, shared_object, schema_owner FROM seams ORDER BY id")
        if str(s["id"]) not in outside
        and str(s["party_a"]) in known
        and str(s["party_b"]) in known
        and str(s["party_a"]) != str(s["party_b"])
    ]


def _owner(seam: dict[str, Any]) -> str:
    """The party that owns the shared thing, when the seam names one of its two parties."""

    owner = str(seam["schema_owner"] or "").strip()
    return owner if owner in (str(seam["party_a"]), str(seam["party_b"])) else ""


def layer_plan(conn: sqlite3.Connection) -> LayerPlan:
    """The rows every survey figure is drawn in, top first, and the sentence that says why."""

    outside = set(outside_survey_subsystems(conn))
    try:
        subs = rows(
            conn,
            "SELECT id, name, layer FROM subsystems"
            " ORDER BY CASE WHEN priority IS NULL THEN 1 ELSE 0 END, priority, id",
        )
    except sqlite3.OperationalError:
        subs = rows(conn, "SELECT id, name, layer FROM subsystems ORDER BY id")
    subs = [s for s in subs if str(s["id"]) not in outside]
    names = {str(s["id"]): " ".join(str(s["name"] or s["id"]).split()) for s in subs}
    members: dict[str, list[str]] = {}
    for s in subs:
        layer = str(s["layer"] or "").strip()
        members.setdefault(layer, []).append(str(s["id"]))
    present = [layer for layer in members if layer != _NO_LAYER]
    recorded = _recorded_order(conn)
    tail = [_NO_LAYER] if _NO_LAYER in members else []
    if recorded is not None:
        named = dict(recorded["layers"])
        ordered = [layer for layer, _ in recorded["layers"] if layer in members]
        left = sorted(layer for layer in present if layer not in named)
        layers = tuple((layer, named.get(layer) or _display(layer)) for layer in [*ordered, *left, *tail])
        note = f"Layers follow {recorded['principle'].rstrip('.')}, the order the survey recorded."
        if left:
            note += (
                f" {', '.join(_display(x) for x in left)} {'is' if len(left) == 1 else 'are'} not in that order"
                f" and {'is' if len(left) == 1 else 'are'} drawn after it."
            )
        return LayerPlan(
            layers,
            {k: tuple(v) for k, v in members.items()},
            names,
            {k: v for k, v in recorded["labels"].items() if k in names},
            True,
            recorded["principle"],
            note,
        )
    layer_of = {sid: layer for layer, ids in members.items() for sid in ids}
    score = dict.fromkeys(present, 0)
    owned_any = False
    for seam in surveyed_seams(conn):
        owner = _owner(seam)
        a, b = str(seam["party_a"]), str(seam["party_b"])
        la, lb = layer_of.get(a, _NO_LAYER), layer_of.get(b, _NO_LAYER)
        if not owner or la == lb or _NO_LAYER in (la, lb):
            continue
        owned_any = True
        user = b if owner == a else a
        score[layer_of[owner]] -= 1
        score[layer_of[user]] += 1
    if owned_any:
        ordered = sorted(present, key=lambda layer: (-score[layer], layer))
        note = (
            "No layer order is recorded for this codebase, so the rows are ordered by what the layers share:"
            " a layer that owns what another layer uses is drawn below it."
        )
        principle = "ownership of what the layers share"
    else:
        ordered = sorted(present)
        note = (
            "No layer order is recorded for this codebase, and no boundary between layers names its owner,"
            " so the rows are in alphabetical order."
        )
        principle = "alphabetical order"
    return LayerPlan(
        tuple((layer, _display(layer)) for layer in [*ordered, *tail]),
        {k: tuple(v) for k, v in members.items()},
        names,
        {},
        False,
        principle,
        note,
    )


# ---------------------------------------------------------------------------
# What each subsystem holds.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Holdings:
    """One subsystem's files and findings, as the figures count them."""

    read: int = 0
    changed: int = 0
    unread: int = 0
    excluded: int = 0
    open_by_severity: tuple[tuple[str, int], ...] = ()
    repaired: int = 0

    @property
    def to_read(self) -> int:
        return self.read + self.changed + self.unread

    @property
    def open(self) -> int:
        return sum(n for _s, n in self.open_by_severity)

    def worst(self) -> str:
        return next((s for s, n in self.open_by_severity if n), "")


def holdings(conn: sqlite3.Connection) -> dict[str, Holdings]:
    """Files by standing and findings by state, per subsystem."""

    files: dict[str, dict[str, int]] = {}
    if table_exists(conn, "file_standing"):
        for r in rows(
            conn,
            "SELECT subsystem_id, standing_state, COUNT(*) AS n FROM file_standing"
            f" WHERE {survey_filter(conn)} GROUP BY subsystem_id, standing_state",
        ):
            files.setdefault(str(r["subsystem_id"]), {})[str(r["standing_state"])] = int(r["n"])
    found: dict[str, dict[str, int]] = {}
    repaired: dict[str, int] = {}
    if table_exists(conn, "finding_state_current"):
        for r in rows(
            conn,
            "SELECT v.subsystem_id, f.severity, v.resolution_state, COUNT(*) AS n"
            "  FROM finding_state_current v JOIN findings f ON f.finding_id = v.finding_id"
            " GROUP BY v.subsystem_id, f.severity, v.resolution_state",
        ):
            sid = str(r["subsystem_id"])
            if r["resolution_state"] == "open":
                sev = str(r["severity"] or "LOW").upper()
                found.setdefault(sid, {})[sev] = found.get(sid, {}).get(sev, 0) + int(r["n"])
            elif r["resolution_state"] in _REPAIRED:
                repaired[sid] = repaired.get(sid, 0) + int(r["n"])
    out: dict[str, Holdings] = {}
    for sid in {*files, *found, *repaired}:
        f = files.get(sid, {})
        out[sid] = Holdings(
            read=f.get("examined", 0),
            changed=f.get("examined-stale", 0),
            unread=f.get("scoped-unread", 0),
            excluded=f.get("excluded", 0),
            open_by_severity=tuple((s, found.get(sid, {}).get(s, 0)) for s in SEVERITIES),
            repaired=repaired.get(sid, 0),
        )
    return out


def _plural(n: int, noun: str, many: str | None = None) -> str:
    return f"{n} {noun}" if n == 1 else f"{n} {many or noun + 's'}"


def _open_words(h: Holdings) -> str:
    if not h.open:
        return "no open findings"
    parts = [f"{n} {_SEVERITY_LABELS.get(s, s).lower()}" for s, n in h.open_by_severity if n]
    return f"{_plural(h.open, 'open finding')} ({', '.join(parts)})"


# ---------------------------------------------------------------------------
# The figure model and shared drawing.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class FigureRow:
    """One subsystem as a figure prints it beside its marks."""

    sid: str
    label: str
    name: str
    layer: str
    href: str
    holdings: Holdings = field(default_factory=Holdings)


@dataclass(frozen=True)
class SurveyDiagram(Diagram):
    """A survey figure: the shared model, plus the subsystems it prints in layer order."""

    figure_rows: tuple[FigureRow, ...] = ()
    layer_names: tuple[tuple[str, str], ...] = ()
    # Per-mark detail a drawer needs and the model does not name as a record:
    # a file's (subsystem, path, standing), in drawing order.
    marks: tuple[tuple[str, ...], ...] = ()


def figure_rows(conn: sqlite3.Connection, plan: LayerPlan) -> tuple[FigureRow, ...]:
    held = holdings(conn)
    layer_of = plan.layer_of()
    return tuple(
        FigureRow(sid, plan.label(sid), plan.names[sid], layer_of[sid], subsystem_page(sid, plan.names[sid]), held.get(sid, Holdings()))
        for sid in plan.order()
    )


def _attr(value: str) -> str:
    return escape(value, quote=True)


def _title(text: str) -> str:
    return f"<title>{escape(text, quote=False)}</title>"


def _rect(x: float, y: float, w: float, h: float, fill: str, *, stroke: str = "", rx: float = 2, extra: str = "") -> str:
    edge = f' stroke="{stroke}" stroke-width="1.2"' if stroke else ""
    return f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" rx="{_n(rx)}" fill="{fill}"{edge}{extra}/>'


def _legend(items: Sequence[tuple[str, str, str]], x: float, y: float, width: float) -> tuple[list[str], float]:
    """Swatches and words in rows: (fill, stroke, words). Returns the parts and the height used."""

    parts: list[str] = []
    cx, cy = x, y
    for fill, stroke, words in items:
        w = 30 + len(words) * 6.4 + 18
        if cx + w > x + width and cx > x:
            cx, cy = x, cy + 20
        parts.append(_rect(cx, cy, 14, 12, fill, stroke=stroke))
        parts.append(svg_text([words], cx + 20, cy + 6, size=11, anchor="start", fill="var(--text-muted)"))
        cx += w
    return parts, cy - y + 20


_SEVERITY_FILL = {s: f"var(--severity-{s.lower()})" for s in SEVERITIES}
_REPAIRED_FILL = "var(--rule-strong)"


# ---------------------------------------------------------------------------
# Boundary matrix.
# ---------------------------------------------------------------------------


def boundary_matrix_model(conn: sqlite3.Connection) -> SurveyDiagram:
    """Subsystem by subsystem in layer order: a filled square where the two share a boundary."""

    title = "Boundary matrix"
    caption = "Which subsystems share a boundary?"
    seams = surveyed_seams(conn)
    plan = layer_plan(conn)
    if not seams:
        return SurveyDiagram(KIND_MATRIX, "", title, caption, below="No boundary between two subsystems is recorded, so no matrix is drawn.")
    figure = figure_rows(conn, plan)
    index = {r.sid: i for i, r in enumerate(figure)}
    pairs: dict[tuple[str, str], list[str]] = {}
    for s in seams:
        a, b = str(s["party_a"]), str(s["party_b"])
        if a in index and b in index:
            pairs.setdefault((a, b), []).append(str(s["id"]))
            pairs.setdefault((b, a), []).append(str(s["id"]))
    nodes = []
    for (a, b), ids in sorted(pairs.items(), key=lambda kv: (index[kv[0][0]], index[kv[0][1]])):
        nodes.append(
            DiagramNode(
                f"pair:{a}:{b}",
                f"{a} and {b}",
                index[a],
                index[b],
                detail=", ".join(ids),
                href=f"#{ids[0].lower()}",
                count=len(ids),
            )
        )
    partners: dict[str, list[str]] = {}
    for a, b in pairs:
        partners.setdefault(a, []).append(b)
    items = []
    for r in figure:
        mine = sorted(partners.get(r.sid, []), key=lambda x: index[x])
        n = sum(len(pairs[(r.sid, b)]) for b in mine)
        items.append(
            (
                f"matrix-{r.sid.lower()}",
                f"{r.sid} {r.name}: "
                + (
                    f"{_plural(n, 'boundary', 'boundaries')} with {', '.join(mine)}."
                    if mine
                    else "no boundary recorded."
                )
                + f" {_open_words(r.holdings).capitalize()}; {_plural(r.holdings.repaired, 'finding')} repaired.",
            )
        )
    account = (
        f"Each row and each column is one of {len(figure)} subsystems. A filled square means the two share"
        " at least one recorded boundary, and a darker one more than one; each square links to the first."
        " The bars on the right are each row's open findings by severity, then those repaired.",
        plan.note,
    )
    return SurveyDiagram(
        KIND_MATRIX,
        "",
        title,
        caption,
        (),
        tuple(nodes),
        (),
        account,
        tuple(items),
        read_at="Read from the seams, findings and subsystems tables as they stand.",
        figure_rows=figure,
        layer_names=plan.layers,
    )


def _draw_matrix(diagram: Diagram) -> str:
    assert isinstance(diagram, SurveyDiagram)
    figure = diagram.figure_rows
    n = len(figure)
    cell = 16.0 if n > 40 else 18.0 if n > 30 else 22.0 if n > 20 else 28.0
    gap, layer_w = 8.0, 104.0
    label_w = min(220.0, max(120.0, 36 + max(len(r.label) for r in figure) * 6.6))
    top = 52.0
    # Positions along both axes, with a gap between layers.
    pos: dict[str, float] = {}
    groups: list[tuple[str, float, float]] = []
    p, current = 0.0, None
    for r in figure:
        if current is not None and r.layer != current:
            p += gap
        if r.layer != current:
            groups.append((r.layer, p, p))
            current = r.layer
        pos[r.sid] = p
        groups[-1] = (groups[-1][0], groups[-1][1], p + cell)
        p += cell
    size = p
    x0 = layer_w + label_w
    bars_x = x0 + size + 18
    most = max([r.holdings.open + r.holdings.repaired for r in figure] + [1])
    bar_w = 96.0
    width = bars_x + bar_w + 40
    names = dict(diagram.layer_names)
    body: list[str] = []
    body.append(svg_text(["Findings"], bars_x, top - 12, size=11, weight="600", anchor="start", fill="var(--text-muted)"))
    for layer, a, b in groups:
        body.append(svg_text(_wrap(names.get(layer, layer), 14)[:2], 0, top + (a + b) / 2, size=11, weight="600", anchor="start", fill="var(--text-muted)"))
    filled = {(node.row, node.column): node for node in diagram.nodes}
    unit = bar_w / most
    for i, r in enumerate(figure):
        y = top + pos[r.sid]
        body.append(f'<g data-sub="{_attr(r.sid)}">' + svg_text([f"{r.sid}  {_fit(r.label, int(label_w / 6.4) - 6)}"], x0 - 8, y + cell / 2, size=11, anchor="end") + "</g>")
        body.append(
            f'<g data-sub="{_attr(r.sid)}">'
            + svg_text([r.sid], 0, 0, size=11, anchor="start", fill="var(--text-muted)").replace(
                "<text ", f'<text transform="translate({_n(x0 + pos[r.sid] + cell / 2 + 4)} {_n(top - 8)}) rotate(-90)" ', 1
            )
            + "</g>"
        )
        for j, q in enumerate(figure):
            if i == j:
                continue
            x = x0 + pos[q.sid]
            if (i, j) not in filled:
                body.append(_rect(x + 1, y + 1, cell - 2, cell - 2, "var(--canvas-subtle)"))
        fx = bars_x
        for sev, count in r.holdings.open_by_severity:
            if count:
                w = max(3.0, count * unit - 2)
                body.append(_rect(fx, y + cell / 2 - 4, w, 8, _SEVERITY_FILL[sev], rx=1))
                fx += w + 2
        if r.holdings.repaired:
            w = max(3.0, r.holdings.repaired * unit - 2)
            body.append(_rect(fx, y + cell / 2 - 4, w, 8, _REPAIRED_FILL, rx=1))
            fx += w + 2
        total = r.holdings.open + r.holdings.repaired
        if total:
            body.append(svg_text([str(total)], fx + 4, y + cell / 2, size=11, anchor="start", fill="var(--text-muted)"))
    for node in diagram.nodes:
        a, b = figure[node.row], figure[node.column]
        x, y = x0 + pos[b.sid], top + pos[a.sid]
        shade = "var(--accent)" if node.count == 1 else "var(--accent-strong)"
        words = f"{a.sid} {a.name} and {b.sid} {b.name}: {_plural(node.count, 'boundary', 'boundaries')}, {node.detail}"
        body.append(
            f'<g data-node="{_attr(node.record)}" data-sub="{_attr(a.sid)}" data-with="{_attr(b.sid)}">'
            f'<a href="{_attr(node.href)}" aria-label="{_attr(words)}">{_title(words)}'
            + _rect(x + 1, y + 1, cell - 2, cell - 2, shade)
            + "</a></g>"
        )
    height = top + size + 12
    legend_items = [("var(--accent)", "", "One boundary")]
    if any(node.count > 1 for node in diagram.nodes):
        legend_items.append(("var(--accent-strong)", "", "More than one"))
    legend_items += [(_SEVERITY_FILL[s], "", f"Open, {_SEVERITY_LABELS.get(s, s).lower()}") for s in SEVERITIES if any(dict(r.holdings.open_by_severity).get(s) for r in figure)]
    if any(r.holdings.repaired for r in figure):
        legend_items.append((_REPAIRED_FILL, "", "Repaired"))
    parts, used = _legend(legend_items, 0, height + 4, width)
    body += parts
    description = f"{n} subsystems by {n}, {len(diagram.nodes) // 2} pairs sharing a boundary: {diagram.caption}"
    return svg_root(diagram, height + used + 10, description, body, width)


# ---------------------------------------------------------------------------
# Files as squares.
# ---------------------------------------------------------------------------

_SQUARE_STATES = (
    ("examined", "Read", "var(--rule-strong)", ""),
    ("examined-stale", "Changed since read", "var(--signal)", ""),
    ("scoped-unread", "To be read, not yet read", "var(--surface)", "var(--text-subtle)"),
)


def file_squares_model(conn: sqlite3.Connection) -> SurveyDiagram:
    """One square per file the survey means to read, a row per subsystem in layer order."""

    title = "Files to read"
    caption = "Which of the files the survey means to read has it read?"
    plan = layer_plan(conn)
    figure = figure_rows(conn, plan)
    if not table_exists(conn, "file_standing"):
        return SurveyDiagram(KIND_SQUARES, "", title, caption, below="This store records no file standing, so no file is drawn.")
    wanted = {state for state, *_ in _SQUARE_STATES}
    by_sub: dict[str, list[tuple[str, str]]] = {}
    for r in rows(
        conn,
        "SELECT subsystem_id, file_path, standing_state FROM file_standing"
        f" WHERE {survey_filter(conn)} ORDER BY subsystem_id, file_path",
    ):
        if str(r["standing_state"]) in wanted:
            by_sub.setdefault(str(r["subsystem_id"]), []).append((str(r["standing_state"]), str(r["file_path"])))
    drawn = [r for r in figure if by_sub.get(r.sid)]
    if not drawn:
        return SurveyDiagram(KIND_SQUARES, "", title, caption, below="No subsystem has a file it means to read, so no square is drawn.")
    rank = {state: i for i, (state, *_r) in enumerate(_SQUARE_STATES)}
    nodes, marks, items = [], [], []
    for lane, r in enumerate(drawn):
        files = sorted(by_sub[r.sid], key=lambda f: (rank[f[0]], f[1]))
        nodes.append(DiagramNode(f"files:{r.sid}", r.sid, lane, 0, href=r.href, count=len(files)))
        marks += [(r.sid, path, state) for state, path in files]
        h = r.holdings
        words = [f"{h.read} read"]
        if h.changed:
            words.append(f"{h.changed} changed since read")
        if h.unread:
            words.append(f"{h.unread} not yet read")
        excluded = f"; {h.excluded} more excluded" if h.excluded else ""
        items.append((f"files-{r.sid.lower()}", f"{r.sid} {r.name}: {_plural(len(files), 'file')} to read, {', '.join(words)}{excluded}."))
    total = len(marks)
    read = sum(1 for m in marks if m[2] == "examined")
    changed = sum(1 for m in marks if m[2] == "examined-stale")
    account = (
        f"One square per file the survey means to read, {total} in all: {read} read, {changed} changed since"
        f" they were read and {total - read - changed} not yet read. Excluded files are not drawn; each row"
        " says how many it has. Hover over a square for its path; the table below lists every file.",
        plan.note,
    )
    return SurveyDiagram(
        KIND_SQUARES,
        "",
        title,
        caption,
        (),
        tuple(nodes),
        (),
        account,
        tuple(items),
        read_at="Read from the file ledger as it stands.",
        figure_rows=tuple(drawn),
        layer_names=plan.layers,
        marks=tuple(marks),
    )


def _draw_squares(diagram: Diagram) -> str:
    assert isinstance(diagram, SurveyDiagram)
    width = 960.0
    label_w, pitch, side = 250.0, 9.0, 7.0
    per_line = int((width - label_w - 10) // pitch)
    by_sub: dict[str, list[tuple[str, str]]] = {}
    for sid, path, state in diagram.marks:
        by_sub.setdefault(sid, []).append((path, state))
    fills = {state: (fill, stroke) for state, _label, fill, stroke in _SQUARE_STATES}
    names = dict(diagram.layer_names)
    body: list[str] = []
    y = 6.0
    current = None
    for r in diagram.figure_rows:
        if r.layer != current:
            current = r.layer
            y += 8
            body.append(svg_text([names.get(r.layer, r.layer)], 0, y + 6, size=11, weight="600", anchor="start", fill="var(--text-muted)"))
            y += 18
        files = by_sub[r.sid]
        lines = (len(files) + per_line - 1) // per_line
        row_h = max(30.0, lines * pitch + 6)
        node = next(n for n in diagram.nodes if n.record == f"files:{r.sid}")
        h = r.holdings
        sub = f"{h.read + h.changed} of {h.to_read} read" + (f", {h.changed} changed" if h.changed else "") + (f"; {h.excluded} excluded" if h.excluded else "")
        squares = []
        for i, (path, state) in enumerate(files):
            fill, stroke = fills[state]
            sx = label_w + (i % per_line) * pitch
            sy = y + 2 + (i // per_line) * pitch
            squares.append(
                f'<rect x="{_n(sx)}" y="{_n(sy)}" width="{_n(side)}" height="{_n(side)}" fill="{fill}"'
                + (f' stroke="{stroke}" stroke-width="1"' if stroke else "")
                + f">{_title(path)}</rect>"
            )
        words = f"{r.sid} {r.name}: {sub}"
        body.append(
            f'<g data-node="{_attr(node.record)}" data-sub="{_attr(r.sid)}">'
            f'<a href="{_attr(node.href)}" aria-label="{_attr(words)}">'
            + svg_text([f"{r.sid}  {_fit(r.label, 30)}"], 10, y + 7, size=12, weight="600", anchor="start")
            + svg_text([sub], 10, y + 22, size=11, anchor="start", fill="var(--text-muted)")
            + "</a>"
            + "".join(squares)
            + "</g>"
        )
        y += row_h + 6
    present = {state for _sid, _path, state in diagram.marks}
    parts, used = _legend([(fill, stroke, label) for state, label, fill, stroke in _SQUARE_STATES if state in present], 0, y + 4, width)
    body += parts
    description = f"{len(diagram.marks)} squares in {len(diagram.nodes)} rows: {diagram.caption}"
    return svg_root(diagram, y + used + 10, description, body, width)


# ---------------------------------------------------------------------------
# Findings as dots.
# ---------------------------------------------------------------------------

_DOT_RADIUS = {"CRITICAL": 5.5, "HIGH": 4.6, "MEDIUM": 3.8, "LOW": 3.0}
_OPEN_FILL = "var(--disposition-defect)"


def finding_dots_model(conn: sqlite3.Connection) -> SurveyDiagram:
    """One dot per finding, by subsystem in layer order: open above the line, repaired below."""

    title = "Findings by subsystem"
    caption = "Where are the findings, and which are still open?"
    plan = layer_plan(conn)
    figure = figure_rows(conn, plan)
    if not table_exists(conn, "finding_state_current"):
        return SurveyDiagram(KIND_DOTS, "", title, caption, below="This store records no finding state, so no dot is drawn.")
    index = {r.sid: i for i, r in enumerate(figure)}
    found = rows(
        conn,
        "SELECT f.finding_id, v.subsystem_id, f.severity, v.resolution_state"
        "  FROM finding_state_current v JOIN findings f ON f.finding_id = v.finding_id"
        " ORDER BY f.finding_id",
    )
    order = {s: i for i, s in enumerate(SEVERITIES)}
    drawn = [
        f for f in found
        if str(f["subsystem_id"]) in index and f["resolution_state"] in ("open", *_REPAIRED)
    ]
    if not drawn:
        return SurveyDiagram(KIND_DOTS, "", title, caption, below="No finding is open or repaired, so no dot is drawn.")
    drawn.sort(key=lambda f: (index[str(f["subsystem_id"])], f["resolution_state"] != "open", order.get(str(f["severity"] or "LOW").upper(), 9), str(f["finding_id"])))
    nodes = []
    stack: dict[tuple[str, bool], int] = {}
    on_page = ("open", "fixed-pending-verification")
    for f in drawn:
        sid, fid = str(f["subsystem_id"]), str(f["finding_id"])
        is_open = f["resolution_state"] == "open"
        level = stack.get((sid, is_open), 0)
        stack[(sid, is_open)] = level + 1
        sev = str(f["severity"] or "LOW").upper()
        href = f"#{fid.lower()}" if f["resolution_state"] in on_page else f"resolved-findings.html#{fid.lower()}"
        nodes.append(
            DiagramNode(
                f"finding:{fid}", fid, 0 if is_open else 1, index[sid],
                detail=str(f["resolution_state"]), href=href, count=level, tone=sev,
            )
        )
    left_out = len([f for f in found if f["resolution_state"] not in ("open", *_REPAIRED)])
    opened = sum(1 for n in nodes if n.row == 0)
    account = [
        f"One dot per finding: {opened} open above the line, {len(nodes) - opened} repaired below it. A larger dot"
        " is more severe. Each dot links to its finding.",
        plan.note,
    ]
    if left_out:
        account.insert(1, f"{_plural(left_out, 'finding')} ruled out or accepted {'is' if left_out == 1 else 'are'} not drawn.")
    items = []
    for r in figure:
        h = r.holdings
        if h.open or h.repaired:
            items.append((f"dots-{r.sid.lower()}", f"{r.sid} {r.name}: {_open_words(h)}; {h.repaired} repaired."))
    return SurveyDiagram(
        KIND_DOTS, "", title, caption, (), tuple(nodes), (), tuple(account), tuple(items),
        read_at="Read from the findings and their resolution events as they stand.",
        figure_rows=figure, layer_names=plan.layers,
    )


def _draw_dots(diagram: Diagram) -> str:
    assert isinstance(diagram, SurveyDiagram)
    figure = diagram.figure_rows
    width, pad_l, pad_r, pitch = 960.0, 74.0, 12.0, 11.0
    step = (width - pad_l - pad_r) / len(figure)
    x = {r.sid: pad_l + step * (i + 0.5) for i, r in enumerate(figure)}
    most_open = max([n.count + 1 for n in diagram.nodes if n.row == 0] + [1])
    most_fixed = max([n.count + 1 for n in diagram.nodes if n.row == 1] + [0])
    line_open = 14 + most_open * pitch + 4
    line_fixed = line_open + 56
    bottom = line_fixed + (most_fixed * pitch + 8 if most_fixed else 22)
    body: list[str] = [
        _rect(pad_l, line_open, width - pad_l - pad_r, 1, "var(--rule-strong)", rx=0),
        _rect(pad_l, line_fixed, width - pad_l - pad_r, 1, "var(--rule-strong)", rx=0),
        svg_text(["Open"], 0, line_open - 6, size=11, weight="600", anchor="start", fill="var(--text-muted)"),
        svg_text(["Repaired"], 0, line_fixed + 10, size=11, weight="600", anchor="start", fill="var(--text-muted)"),
    ]
    if not most_fixed:
        body.append(svg_text(["None repaired yet."], pad_l + 4, line_fixed + 12, size=11, anchor="start", fill="var(--text-muted)"))
    for r in figure:
        body.append(
            f'<g data-sub="{_attr(r.sid)}">'
            + svg_text([r.sid], 0, 0, size=11, anchor="start", fill="var(--text-muted)").replace(
                "<text ", f'<text transform="translate({_n(x[r.sid] + 4)} {_n(line_fixed - 6)}) rotate(-90)" ', 1
            )
            + "</g>"
        )
    groups: list[tuple[str, float, float]] = []
    for r in figure:
        if groups and groups[-1][0] == r.layer:
            groups[-1] = (r.layer, groups[-1][1], x[r.sid])
        else:
            groups.append((r.layer, x[r.sid], x[r.sid]))
    names = dict(diagram.layer_names)
    for i, (layer, a, b) in enumerate(groups):
        y = bottom + 10 + (i % 2) * 14
        body.append(_rect(a - step * 0.4, bottom + 2, b - a + step * 0.8, 1.5, "var(--rule-strong)", rx=0))
        body.append(svg_text([_fit(names.get(layer, layer), max(4, int((b - a + step) / 6.6)))], (a + b) / 2, y + 4, size=11, fill="var(--text-muted)"))
    states = labels("finding_resolution_state")
    for node in diagram.nodes:
        r = figure[node.column]
        cx = x[r.sid]
        cy = line_open - 8 - node.count * pitch if node.row == 0 else line_fixed + 8 + node.count * pitch
        fill = _OPEN_FILL if node.row == 0 else _REPAIRED_FILL
        words = f"{node.label}, {_SEVERITY_LABELS.get(node.tone, node.tone).lower()}, {states.get(node.detail, node.detail).lower()}, in {r.sid} {r.name}"
        body.append(
            f'<g data-node="{_attr(node.record)}" data-sub="{_attr(r.sid)}">'
            f'<a href="{_attr(node.href)}" aria-label="{_attr(words)}">{_title(words)}'
            f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="{_n(_DOT_RADIUS.get(node.tone, 3.0))}" fill="{fill}"/></a></g>'
        )
    height = bottom + 40
    legend = [(_OPEN_FILL, "", "Open")]
    if most_fixed:
        legend.append((_REPAIRED_FILL, "", "Repaired"))
    parts, used = _legend(legend, 0, height, width)
    body += parts
    body.append(svg_text(["A larger dot is more severe."], 200, height + 6, size=11, anchor="start", fill="var(--text-muted)"))
    description = f"{len(diagram.nodes)} dots over {len(figure)} subsystems: {diagram.caption}"
    return svg_root(diagram, height + used + 8, description, body, width)


# ---------------------------------------------------------------------------
# The layer map.
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LayerFlow:
    """What crosses into and out of one layer: per other layer, the boundaries by direction."""

    within: tuple[str, ...] = ()
    # (other layer, seam ids): the other layer owns what this one uses.
    into: tuple[tuple[str, tuple[str, ...]], ...] = ()
    # (other layer, seam ids): this layer owns what the other uses.
    out: tuple[tuple[str, tuple[str, ...]], ...] = ()
    # (other layer, seam ids): neither party is recorded as the owner.
    both: tuple[tuple[str, tuple[str, ...]], ...] = ()


def layer_flows(plan: LayerPlan, seams: Sequence[dict[str, Any]]) -> dict[str, LayerFlow]:
    """Boundaries between layers, by direction: an owner's layer sends to its user's."""

    layer_of = plan.layer_of()
    acc: dict[str, dict[str, dict[str, list[str]]]] = {
        layer: {"into": {}, "out": {}, "both": {}} for layer, _name in plan.layers
    }
    within: dict[str, list[str]] = {}
    for seam in seams:
        sid, a, b = str(seam["id"]), str(seam["party_a"]), str(seam["party_b"])
        if a not in layer_of or b not in layer_of:
            continue
        la, lb = layer_of[a], layer_of[b]
        if la == lb:
            within.setdefault(la, []).append(sid)
            continue
        owner = _owner(seam)
        if owner:
            lo, lu = (la, lb) if owner == a else (lb, la)
            acc[lo]["out"].setdefault(lu, []).append(sid)
            acc[lu]["into"].setdefault(lo, []).append(sid)
        else:
            acc[la]["both"].setdefault(lb, []).append(sid)
            acc[lb]["both"].setdefault(la, []).append(sid)

    def ranked(d: dict[str, list[str]]) -> tuple[tuple[str, tuple[str, ...]], ...]:
        return tuple((k, tuple(v)) for k, v in sorted(d.items(), key=lambda kv: (-len(kv[1]), kv[0])))

    return {
        layer: LayerFlow(tuple(within.get(layer, ())), ranked(f["into"]), ranked(f["out"]), ranked(f["both"]))
        for layer, f in acc.items()
    }


def layer_map_model(conn: sqlite3.Connection) -> SurveyDiagram:
    """Each layer a row of tiles sized by files; what crosses in and out beside it; each boundary a hidden line."""

    title = "Layer map"
    caption = "What are the parts, layer by layer, and which boundaries join them?"
    plan = layer_plan(conn)
    figure = figure_rows(conn, plan)
    if not figure:
        return SurveyDiagram(KIND_LAYER_MAP, "", title, caption, below="No subsystem is recorded, so no layer is drawn.")
    seams = surveyed_seams(conn)
    index = {r.sid: i for i, r in enumerate(figure)}
    nodes = tuple(
        DiagramNode(f"tile:{r.sid}", r.label, 0, i, detail=r.name, href=r.href, count=r.holdings.to_read, tone=r.holdings.worst())
        for i, r in enumerate(figure)
    )
    edges = tuple(
        DiagramEdge(
            f"seam:{s['id']}",
            f"tile:{s['party_a']}",
            f"tile:{s['party_b']}",
            label=str(s["shared_object"] or ""),
            href=f"seams.html#{str(s['id']).lower()}",
            # The owner, when the seam names one of its parties; the arrow points away from it.
            style=_owner(s),
        )
        for s in seams
        if str(s["party_a"]) in index and str(s["party_b"]) in index
    )
    by_sub: dict[str, list[str]] = {}
    for s in seams:
        a, b, sid = str(s["party_a"]), str(s["party_b"]), str(s["id"])
        owner = _owner(s)
        for me, other in ((a, b), (b, a)):
            how = "" if not owner else (", which it owns" if owner == me else f", owned by {other}")
            by_sub.setdefault(me, []).append(f"{sid} with {other}{how}")
    items = []
    for r in figure:
        held = by_sub.get(r.sid, [])
        said = "; ".join(held) if held else "no recorded boundary"
        items.append((f"layer-map-{r.sid.lower()}", f"{r.sid} {r.name} ({plan.display(r.layer)}): {said}."))
    flows = layer_flows(plan, seams)
    both = sum(len(v) for f in flows.values() for _k, v in f.both) // 2
    owned = sum(len(v) for f in flows.values() for _k, v in f.out)
    within = sum(len(f.within) for f in flows.values())
    account = [
        f"{_plural(len(figure), 'subsystem')} in {_plural(len(plan.layers), 'layer')}. A tile's width is its share of"
        " its layer's files to read, and the bar along its foot is how many of them have been read. Beside each"
        f" layer are the layers it shares boundaries with: {owned} between layers name an owner, {both} do not, and"
        f" {within} {'is' if within == 1 else 'are'} within one layer.",
        "Select a tile to draw its boundaries and dim the parts it has none with; select it again to open its page."
        " The list below says each subsystem's boundaries in words.",
        plan.note,
    ]
    return SurveyDiagram(
        KIND_LAYER_MAP,
        "",
        title,
        caption,
        (),
        nodes,
        edges,
        tuple(account),
        tuple(items),
        read_at="Read from the subsystems, their files, findings and boundaries as they stand.",
        figure_rows=figure,
        layer_names=plan.layers,
    )


def _flow_text(x: float, y: float, anchor: str, pieces: Sequence[tuple[str, bool]], subs: str) -> str:
    muted = ' fill="var(--text-muted)"'
    spans = "".join(
        f'<tspan font-weight="{700 if bold else 400}"{"" if bold else muted}>{escape(t, quote=False)}</tspan>'
        for t, bold in pieces
    )
    return (
        f'<text class="flow-line" data-subs="{_attr(subs)}" x="{_n(x)}" y="{_n(y)}" text-anchor="{anchor}"'
        f' font-family="var(--heading)" font-size="12" fill="var(--text)">{spans}</text>'
    )


def _strip_widths(values: Sequence[int], avail: float, least: float) -> list[float]:
    """Widths proportional to `values` within `avail`, none under `least`."""

    widths = [least] * len(values)
    free = list(range(len(values)))
    rest = avail
    while free:
        total = sum(values[i] for i in free)
        if total <= 0:
            for i in free:
                widths[i] = max(least, rest / len(free))
            break
        small = [i for i in free if rest * values[i] / total < least]
        if not small:
            for i in free:
                widths[i] = rest * values[i] / total
            break
        rest -= least * len(small)
        free = [i for i in free if i not in small]
    over = sum(widths)
    return [w * avail / over for w in widths] if over > avail else widths


def _draw_layer_map(diagram: Diagram) -> str:
    assert isinstance(diagram, SurveyDiagram)
    figure = diagram.figure_rows
    names = dict(diagram.layer_names)
    # The flows are recomputed from the model's own edges, so the drawing and the account agree.
    seams = [
        {"id": e.record.split(":", 1)[1], "party_a": e.source.split(":", 1)[1], "party_b": e.target.split(":", 1)[1], "schema_owner": e.style}
        for e in diagram.edges
    ]
    members: dict[str, tuple[str, ...]] = {}
    for r in figure:
        members[r.layer] = (*members.get(r.layer, ()), r.sid)
    plan = LayerPlan(diagram.layer_names, members, {r.sid: r.name for r in figure}, {}, True, "", "")
    flows = layer_flows(plan, seams)
    directed = any(f.into for f in flows.values())
    width, col, head, gap, lh = 960.0, 150.0, 22.0, 3.0, 15.0
    box_x = col if directed else 0.0
    box_w = width - col - box_x
    body: list[str] = []
    if directed:
        body.append(svg_text(["In from"], box_x - 12, 10, size=11, weight="600", anchor="end", fill="var(--text-muted)"))
    body.append(svg_text(["Out to" if directed else "Shares boundaries with"], box_x + box_w + 12, 10, size=11, weight="600", anchor="start", fill="var(--text-muted)"))
    tiles: dict[str, tuple[float, float, float, float, list[str]]] = {}
    y = 24.0
    for layer, _name in diagram.layer_names:
        subs = [r for r in figure if r.layer == layer]
        if not subs:
            continue
        flow = flows.get(layer, LayerFlow())
        subs.sort(key=lambda r: (-r.holdings.to_read, r.sid))
        free = box_w - 16 - gap * (len(subs) - 1)
        widths = _strip_widths([r.holdings.to_read for r in subs], free, min(52.0, free / len(subs)))
        labels_in: list[list[str]] = []
        for r, w in zip(subs, widths, strict=True):
            chars = int((w - 14) / 6.9)
            words = _wrap(r.label, chars) if chars >= 5 else []
            labels_in.append(words if len(words) <= 2 and all(len(x) <= chars for x in words) else [])
        tile_h = 34 + 14 * max([len(x) for x in labels_in] + [0])
        involved = lambda ids: " ".join(sorted({p for e in seams if e["id"] in ids for p in (e["party_a"], e["party_b"])}))  # noqa: E731
        left = [(involved(ids), [(names.get(o, o) + " ", False), (str(len(ids)), True), (" →", False)]) for o, ids in flow.into]
        right: list[tuple[str, list[tuple[str, bool]]]] = []
        both = dict(flow.both)
        for o, ids in flow.out:
            pieces = [("→ ", False), (names.get(o, o) + " ", False), (str(len(ids)), True)]
            if o in both:
                pieces += [("  ↔ ", False), (str(len(both[o])), True)]
            right.append((involved((*ids, *both.get(o, ()))), pieces))
        for o, ids in flow.both:
            if o not in dict(flow.out):
                right.append((involved(ids), [("↔ " if directed else "", False), (names.get(o, o) + " ", False), (str(len(ids)), True)]))
        row_h = max(head + tile_h + 8, 12 + lh * max(len(left), len(right)) + 6)
        body.append(_rect(box_x + 0.5, y + 0.5, box_w - 1, row_h - 1, "var(--canvas-subtle)", stroke="var(--rule-strong)", rx=4))
        count = _plural(len(subs), "subsystem") + (f", {len(flow.within)} {'boundary' if len(flow.within) == 1 else 'boundaries'} within" if flow.within else "")
        body.append(
            f'<text x="{_n(box_x + 10)}" y="{_n(y + 15)}" font-family="var(--heading)" font-size="13" font-weight="700" fill="var(--text)">'
            f'{escape(names.get(layer, layer), quote=False)}<tspan dx="10" font-size="12" font-weight="400" fill="var(--text-muted)">{escape(count, quote=False)}</tspan></text>'
        )
        for i, (subs_attr, pieces) in enumerate(left):
            body.append(_flow_text(box_x - 12, y + 15 + i * lh, "end", pieces, subs_attr))
        for i, (subs_attr, pieces) in enumerate(right):
            body.append(_flow_text(box_x + box_w + 12, y + 15 + i * lh, "start", pieces, subs_attr))
        tx = box_x + 8
        for r, w, words in zip(subs, widths, labels_in, strict=True):
            tiles[r.sid] = (tx, y + head, w, row_h - head - 8, words)
            tx += w + gap
        y += row_h + 6
    height = y + 4
    # Boundaries, drawn hidden: the page shows a tile's own when it is selected.
    paths: list[str] = []
    pair_seen: dict[tuple[str, str], int] = {}
    for e in seams:
        a, b, owner = e["party_a"], e["party_b"], e["schema_owner"]
        if a not in tiles or b not in tiles:
            continue
        key = (min(a, b), max(a, b))
        k = pair_seen.get(key, 0)
        pair_seen[key] = k + 1
        (ax, ay, aw, _ah, _), (bx, by, bw, _bh, _) = tiles[a], tiles[b]
        shift = 5 * k
        if abs(ay - by) < 1:
            x1, x2 = ax + aw / 2 + shift, bx + bw / 2 + shift
            lift = min(16.0, 8 + abs(x2 - x1) / 40)
            d = f"M {_n(x1)} {_n(ay)} C {_n(x1)} {_n(ay - lift)} {_n(x2)} {_n(by - lift)} {_n(x2)} {_n(by)}"
            ends = {a: (x1, ay, -1), b: (x2, by, -1)}
        else:
            up, down = (a, b) if ay < by else (b, a)
            (ux, uy, uw, uh, _), (dx, dy, dw, _dh, _) = tiles[up], tiles[down]
            x1, y1, x2, y2 = ux + uw / 2 + shift, uy + uh, dx + dw / 2 + shift, dy
            ym = (y1 + y2) / 2
            d = f"M {_n(x1)} {_n(y1)} C {_n(x1)} {_n(ym)} {_n(x2)} {_n(ym)} {_n(x2)} {_n(y2)}"
            ends = {up: (x1, y1, 1), down: (x2, y2, -1)}
        dash = "" if owner else ' stroke-dasharray="6 4"'
        paths.append(
            f'<path class="seam-path" data-edge="seam:{_attr(e["id"])}" data-sub="{_attr(a)}" data-with="{_attr(b)}" d="{d}"'
            f' fill="none" stroke="var(--text)" stroke-width="1.6"{dash}/>'
        )
        if owner:
            user = b if owner == a else a
            hx, hy, sign = ends[user]
            # The head points into the user's tile edge: down onto a top edge, up onto a bottom one.
            tip_y, base_y = hy, hy + 8 * sign
            paths.append(
                f'<polygon class="seam-path" data-sub="{_attr(a)}" data-with="{_attr(b)}"'
                f' points="{_n(hx)},{_n(tip_y)} {_n(hx - 4.5)},{_n(base_y)} {_n(hx + 4.5)},{_n(base_y)}" fill="var(--text)"/>'
            )
    for r in figure:
        if r.sid not in tiles:
            continue
        x, ty, w, h, words = tiles[r.sid]
        node = next(n for n in diagram.nodes if n.record == f"tile:{r.sid}")
        held = r.holdings
        worst = held.worst()
        fill = f"color-mix(in srgb, {_SEVERITY_FILL[worst]} 16%, var(--surface))" if worst else "var(--surface)"
        stroke = _SEVERITY_FILL[worst] if worst else "var(--rule-strong)"
        open_txt = f"{held.open} open" if held.open else ""
        id_w = len(r.sid) * 7.4 + 14
        parts = [_rect(x, ty, w, h, fill, stroke=stroke, rx=3)]
        if w >= id_w:
            parts.append(svg_text([r.sid], x + 7, ty + 11, size=12, weight="700", anchor="start", fill="var(--accent-strong)"))
        if held.open and w >= id_w + len(open_txt) * 6.4 + 10:
            parts.append(svg_text([open_txt], x + w - 7, ty + 11, size=11, weight="700", anchor="end", fill=_SEVERITY_FILL[worst]))
        elif held.open:
            parts.append(f'<circle cx="{_n(x + w - 8)}" cy="{_n(ty + h - 14 if w < id_w + 14 else ty + 10)}" r="4" fill="{_SEVERITY_FILL[worst]}"/>')
        if words:
            parts.append(svg_text(words, x + 7, ty + 26 + (len(words) - 1) * 7.5, size=12, weight="600", anchor="start"))
        if held.to_read and w >= 20:
            track = w - 14
            parts.append(_rect(x + 7, ty + h - 7, track, 3, "var(--canvas-subtle)", rx=0))
            parts.append(_rect(x + 7, ty + h - 7, track * held.read / held.to_read, 3, "var(--rule-strong)", rx=0))
            if held.changed:
                parts.append(_rect(x + 7 + track * held.read / held.to_read, ty + h - 7, track * held.changed / held.to_read, 3, "var(--signal)", rx=0))
        words_said = (
            f"{r.sid} {r.name}, {plan_display(names, r.layer)}: {held.read + held.changed} of {held.to_read} files read, {_open_words(held)}"
        )
        body.append(
            f'<g class="map-tile" data-node="{_attr(node.record)}" data-sub="{_attr(r.sid)}">'
            f'<a href="{_attr(node.href)}" aria-label="{_attr(words_said)}">{_title(words_said)}' + "".join(parts) + "</a></g>"
        )
    body += paths
    legend = [("var(--surface)", "var(--rule-strong)", "Subsystem"), ("var(--rule-strong)", "", "Bar: share of its files read")]
    if any(r.holdings.open for r in figure):
        legend.insert(1, ("color-mix(in srgb, var(--severity-medium) 16%, var(--surface))", "var(--severity-medium)", "Open findings, edged by the most severe"))
    if any(r.holdings.changed for r in figure):
        legend.append(("var(--signal)", "", "Changed since read"))
    parts, used = _legend(legend, 0, height + 4, width)
    body += parts
    if directed:
        body.append(svg_text(["→ the layer on the left owns what the one on the right uses; ↔ neither is recorded as owner"], 0, height + used + 10, size=11, anchor="start", fill="var(--text-muted)"))
        used += 18
    description = f"{len(figure)} subsystems in {len(diagram.layer_names)} layers, with {len(seams)} boundaries: {diagram.caption}"
    return svg_root(diagram, height + used + 12, description, body, width)


# ---------------------------------------------------------------------------
# Hubs and bundles (the overview's map).
# ---------------------------------------------------------------------------

#: At most this many subsystems are drawn as rails.
RAIL_LIMIT = 3
#: A rail carries at least this many boundaries between layers ...
RAIL_FLOOR = 4
#: ... and at least this share of all of them.
RAIL_SHARE = 0.12

RAIL_RULE = (
    f"A subsystem is drawn as a rail when it takes part in at least {RAIL_FLOOR} of the boundaries between"
    f" layers and at least {round(RAIL_SHARE * 100)} in a hundred of them, the busiest first, up to {RAIL_LIMIT};"
    " the boundaries between layers that no rail carries are bundled, one arc per pair of layers."
)


@dataclass(frozen=True)
class Hubs:
    """The rails, each with the boundaries it carries, and the bundles of the rest."""

    # (subsystem, seams it carries), busiest first.
    rails: tuple[tuple[str, tuple[dict[str, Any], ...]], ...]
    # ((upper layer, lower layer), seams), in layer order.
    bundles: tuple[tuple[tuple[str, str], tuple[dict[str, Any], ...]], ...]
    between: int


def hubs_and_bundles(plan: LayerPlan, seams: Sequence[dict[str, Any]]) -> Hubs:
    layer_of = plan.layer_of()
    rank = {layer: i for i, (layer, _n) in enumerate(plan.layers)}
    between = [
        s for s in seams
        if str(s["party_a"]) in layer_of and str(s["party_b"]) in layer_of
        and layer_of[str(s["party_a"])] != layer_of[str(s["party_b"])]
    ]
    least = max(RAIL_FLOOR, len(between) * RAIL_SHARE)
    rails: list[tuple[str, tuple[dict[str, Any], ...]]] = []
    rest = list(between)
    while len(rails) < RAIL_LIMIT:
        counts: dict[str, int] = {}
        for s in rest:
            for party in (str(s["party_a"]), str(s["party_b"])):
                counts[party] = counts.get(party, 0) + 1
        if not counts:
            break
        top, n = min(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        if n < least:
            break
        rails.append((top, tuple(s for s in rest if top in (str(s["party_a"]), str(s["party_b"])))))
        rest = [s for s in rest if top not in (str(s["party_a"]), str(s["party_b"]))]
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for s in rest:
        la, lb = layer_of[str(s["party_a"])], layer_of[str(s["party_b"])]
        key = (la, lb) if rank[la] < rank[lb] else (lb, la)
        grouped.setdefault(key, []).append(s)
    bundles = tuple(sorted(((k, tuple(v)) for k, v in grouped.items()), key=lambda kv: (rank[kv[0][0]], rank[kv[0][1]])))
    return Hubs(tuple(rails), bundles, len(between))


def hubs_model(conn: sqlite3.Connection) -> SurveyDiagram:
    """The layers as rows of tiles; the busiest subsystems drawn once as rails; the rest bundled layer to layer."""

    title = "Map of the parts"
    caption = "What are the parts, and how do the layers connect?"
    plan = layer_plan(conn)
    figure = figure_rows(conn, plan)
    if not figure:
        return SurveyDiagram(KIND_HUBS, "", title, caption, below="No subsystem is recorded, so no map is drawn.")
    seams = surveyed_seams(conn)
    hubs = hubs_and_bundles(plan, seams)
    layer_of = plan.layer_of()
    nodes: list[DiagramNode] = [
        DiagramNode(f"tile:{r.sid}", r.label, 0, i, detail=r.name, href=r.href, count=r.holdings.to_read, tone=r.holdings.worst())
        for i, r in enumerate(figure)
    ]
    items: list[tuple[str, str]] = []
    for k, (sid, carried) in enumerate(hubs.rails):
        nodes.append(DiagramNode(f"rail:{sid}", sid, 1, k, href=subsystem_page(sid, plan.names[sid]), count=len(carried)))
        by_layer: dict[str, list[str]] = {}
        for s in carried:
            other = str(s["party_b"]) if str(s["party_a"]) == sid else str(s["party_a"])
            by_layer.setdefault(layer_of[other], []).append(str(s["id"]))
        for layer, _name in plan.layers:
            if layer in by_layer:
                nodes.append(DiagramNode(f"stop:{sid}:{layer}", str(len(by_layer[layer])), 2, k, detail=layer, count=len(by_layer[layer])))
        said = "; ".join(f"{plan.display(layer)} {len(ids)} ({', '.join(ids)})" for layer, _n in plan.layers if (ids := by_layer.get(layer)))
        items.append((f"rail-{sid.lower()}", f"{sid} {plan.names[sid]}, a rail: {_plural(len(carried), 'boundary', 'boundaries')} between layers, with {said}."))
    edges = []
    for (upper, lower), carried in hubs.bundles:
        owners = {layer_of[o] for s in carried if (o := _owner(s))}
        owner = next(iter(owners)) if len(owners) == 1 and all(_owner(s) for s in carried) else ""
        edges.append(DiagramEdge(f"bundle:{upper}:{lower}", f"layer:{upper}", f"layer:{lower}", label=str(len(carried)), style=owner))
        ids = ", ".join(str(s["id"]) for s in carried)
        items.append((f"bundle-{upper}-{lower}".lower(), f"{plan.display(upper)} and {plan.display(lower)}: {_plural(len(carried), 'boundary', 'boundaries')} ({ids})."))
    on_rails = sum(len(c) for _sid, c in hubs.rails)
    account = [RAIL_RULE]
    if hubs.rails:
        account.append(
            f"Of the {hubs.between} boundaries between layers, {on_rails} {'is' if on_rails == 1 else 'are'} on"
            f" {_plural(len(hubs.rails), 'rail')}; a rail's numbers are how many it shares with each layer. Each layer"
            " counts the boundaries within it, which are not drawn."
        )
    elif hubs.between:
        account.append(
            f"No subsystem takes part in enough of the {hubs.between} boundaries between layers to be a rail, so"
            " every one is bundled. Each layer counts the boundaries within it, which are not drawn."
        )
    else:
        account.append("No boundary is recorded between two layers. Each layer counts the boundaries within it.")
    account.append(
        "Select a tile to mark what it shares a boundary with; select it again to open its page. "
        + plan.note
    )
    return SurveyDiagram(
        KIND_HUBS, "", title, caption, (), tuple(nodes), tuple(edges), tuple(account), tuple(items),
        read_at="Read from the subsystems, their files, findings and boundaries as they stand.",
        figure_rows=figure, layer_names=plan.layers,
        marks=tuple(
            (str(s["id"]), str(s["party_a"]), str(s["party_b"]), _owner(s)) for s in seams
        ),
    )


def _tile_parts(r: FigureRow, x: float, ty: float, w: float, h: float, words: list[str]) -> list[str]:
    held = r.holdings
    worst = held.worst()
    fill = f"color-mix(in srgb, {_SEVERITY_FILL[worst]} 16%, var(--surface))" if worst else "var(--surface)"
    stroke = _SEVERITY_FILL[worst] if worst else "var(--rule-strong)"
    open_txt = f"{held.open} open" if held.open else ""
    id_w = len(r.sid) * 7.4 + 14
    parts = [_rect(x, ty, w, h, fill, stroke=stroke, rx=3)]
    if w >= id_w:
        parts.append(svg_text([r.sid], x + 7, ty + 11, size=12, weight="700", anchor="start", fill="var(--accent-strong)"))
    if held.open and w >= id_w + len(open_txt) * 6.4 + 10:
        parts.append(svg_text([open_txt], x + w - 7, ty + 11, size=11, weight="700", anchor="end", fill=_SEVERITY_FILL[worst]))
    elif held.open:
        parts.append(f'<circle cx="{_n(x + w - 8)}" cy="{_n(ty + h - 14 if w < id_w + 14 else ty + 10)}" r="4" fill="{_SEVERITY_FILL[worst]}"/>')
    if words:
        parts.append(svg_text(words, x + 7, ty + 26 + (len(words) - 1) * 7.5, size=12, weight="600", anchor="start"))
    if held.to_read and w >= 20:
        track = w - 14
        parts.append(_rect(x + 7, ty + h - 7, track, 3, "var(--canvas-subtle)", rx=0))
        parts.append(_rect(x + 7, ty + h - 7, track * held.read / held.to_read, 3, "var(--rule-strong)", rx=0))
        if held.changed:
            parts.append(_rect(x + 7 + track * held.read / held.to_read, ty + h - 7, track * held.changed / held.to_read, 3, "var(--signal)", rx=0))
    return parts


def _tile_words(r: FigureRow, w: float) -> list[str]:
    chars = int((w - 14) / 6.9)
    words = _wrap(r.label, chars) if chars >= 5 else []
    return words if len(words) <= 2 and all(len(x) <= chars for x in words) else []


def _draw_hubs(diagram: Diagram) -> str:
    assert isinstance(diagram, SurveyDiagram)
    figure = diagram.figure_rows
    names = dict(diagram.layer_names)
    seams = [{"id": i, "party_a": a, "party_b": b, "schema_owner": o} for i, a, b, o in diagram.marks]
    members: dict[str, tuple[str, ...]] = {}
    for r in figure:
        members[r.layer] = (*members.get(r.layer, ()), r.sid)
    plan = LayerPlan(diagram.layer_names, members, {r.sid: r.name for r in figure}, {}, True, "", "")
    hubs = hubs_and_bundles(plan, seams)
    layer_of = plan.layer_of()
    by_sid = {r.sid: r for r in figure}
    flows = layer_flows(plan, seams)
    width, rail_w, head, gap = 960.0, 78.0, 22.0, 3.0
    top = 58.0 if hubs.rails else 24.0
    box_x = 150.0 if hubs.bundles else 0.0
    box_w = width - box_x - (18 + len(hubs.rails) * rail_w if hubs.rails else 2)
    rows_at: dict[str, tuple[float, float]] = {}
    tiles: dict[str, tuple[float, float, float, float, list[str]]] = {}
    y = top
    for layer, _name in diagram.layer_names:
        subs = sorted((r for r in figure if r.layer == layer), key=lambda r: (-r.holdings.to_read, r.sid))
        if not subs:
            continue
        free = box_w - 16 - gap * (len(subs) - 1)
        widths = _strip_widths([r.holdings.to_read for r in subs], free, min(52.0, free / len(subs)))
        words = [_tile_words(r, w) for r, w in zip(subs, widths, strict=True)]
        row_h = head + 34 + 14 * max([len(x) for x in words] + [0]) + 6
        rows_at[layer] = (y, row_h)
        tx = box_x + 8
        for r, w, wd in zip(subs, widths, words, strict=True):
            tiles[r.sid] = (tx, y + head, w, row_h - head - 6, wd)
            tx += w + gap
        y += row_h + 6
    height = y + 2
    body: list[str] = []
    # Partners for selection, drawn as nothing: one empty mark per boundary.
    body += [f'<g class="seam-path" data-sub="{_attr(s["party_a"])}" data-with="{_attr(s["party_b"])}"></g>' for s in seams]
    # The bundles, down the left.
    if hubs.bundles:
        body.append(svg_text(["Other boundaries, by layer"], 4, 10, size=11, weight="600", anchor="start", fill="var(--text-muted)"))
        ends: dict[str, list[tuple[tuple[str, str], int]]] = {layer: [] for layer in rows_at}
        rank = {layer: i for i, (layer, _n) in enumerate(diagram.layer_names)}
        for i, ((upper, lower), _c) in enumerate(hubs.bundles):
            ends[upper].append(((upper, lower), i))
            ends[lower].append(((upper, lower), i))
        at: dict[tuple[int, str], float] = {}
        for layer, es in ends.items():
            es.sort(key=lambda e: rank[e[0][1] if e[0][0] == layer else e[0][0]])
            ry, rh = rows_at[layer]
            for j, (_pair, i) in enumerate(es):
                at[(i, layer)] = ry + rh * (j + 1) / (len(es) + 1)
        spans = [rank[lw] - rank[up] for (up, lw), _c in hubs.bundles]
        most = max([*spans, 1])
        order = sorted(range(len(hubs.bundles)), key=lambda i: -spans[i])
        for i in order:
            (upper, lower), carried = hubs.bundles[i]
            edge = diagram.edges[i]
            y1, y2 = at[(i, upper)], at[(i, lower)]
            reach = 30 + (box_x - 58) * spans[i] / most
            x0 = box_x - 1
            d = f"M {_n(x0)} {_n(y1)} C {_n(x0 - reach * 1.33)} {_n(y1)} {_n(x0 - reach * 1.33)} {_n(y2)} {_n(x0)} {_n(y2)}"
            subs = " ".join(sorted({p for s in carried for p in (str(s["party_a"]), str(s["party_b"]))}))
            sw = min(7.0, 1.2 + len(carried) * 0.9)
            dash = "" if edge.style else ' stroke-dasharray="6 4"'
            said = f"{names.get(upper, upper)} and {names.get(lower, lower)}: {_plural(len(carried), 'boundary', 'boundaries')}"
            body.append(
                f'<path class="bundle" data-edge="{_attr(edge.record)}" data-subs="{_attr(subs)}" d="{d}" fill="none"'
                f' stroke="var(--accent)" stroke-width="{_n(sw)}" stroke-opacity=".6"{dash}>{_title(said)}</path>'
            )
            body.append(
                f'<text class="bundle-count" data-subs="{_attr(subs)}" x="{_n(x0 - reach - 4)}" y="{_n((y1 + y2) / 2 + 4)}" text-anchor="end"'
                f' font-family="var(--heading)" font-size="12" font-weight="700" fill="var(--text)" stroke="var(--surface)"'
                f' stroke-width="4" paint-order="stroke">{len(carried)}</text>'
            )
    # The layers.
    for layer, (ry, rh) in rows_at.items():
        within = len(flows.get(layer, LayerFlow()).within)
        count = _plural(len(members[layer]), "subsystem") + (f", {within} {'boundary' if within == 1 else 'boundaries'} within" if within else "")
        body.append(_rect(box_x + 0.5, ry + 0.5, box_w - 1, rh - 1, "var(--canvas-subtle)", stroke="var(--rule-strong)", rx=4))
        body.append(
            f'<text x="{_n(box_x + 10)}" y="{_n(ry + 15)}" font-family="var(--heading)" font-size="13" font-weight="700" fill="var(--text)">'
            f'{escape(names.get(layer, layer), quote=False)}<tspan dx="10" font-size="12" font-weight="400" fill="var(--text-muted)">{escape(count, quote=False)}</tspan></text>'
        )
    # The rails: one column each, a stop on every layer it shares a boundary with.
    rail_x = [box_x + box_w + 18 + rail_w * k + rail_w / 2 for k in range(len(hubs.rails))]
    stops: list[dict[str, list[str]]] = []
    for sid, carried in hubs.rails:
        m: dict[str, list[str]] = {}
        for s in carried:
            other = str(s["party_b"]) if str(s["party_a"]) == sid else str(s["party_a"])
            m.setdefault(layer_of[other], []).append(other)
        stops.append(m)
    for layer, (ry, rh) in rows_at.items():
        far = max([k for k, (sid, _c) in enumerate(hubs.rails) if layer in stops[k] or layer_of[sid] == layer] + [-1])
        if far >= 0:
            body.append(_rect(box_x + box_w, ry + rh / 2 - 0.5, rail_x[far] - box_x - box_w, 1, "var(--rule-strong)", rx=0))
    for k, (sid, carried) in enumerate(hubs.rails):
        cx = rail_x[k]
        ys = [rows_at[g][0] + rows_at[g][1] / 2 for g in (*stops[k], layer_of[sid])]
        y_top, y_bot = min([top - 6, *ys]), max(ys)
        body.append(_rect(cx - 1.75, y_top, 3.5, y_bot - y_top, "var(--accent-strong)", rx=1.75))
        hub = by_sid[sid]
        node = next(n for n in diagram.nodes if n.record == f"rail:{sid}")
        said = f"{sid} {hub.name}, a rail: on {_plural(len(carried), 'boundary', 'boundaries')} between layers"
        lines = _wrap(hub.label, 12)[:2]
        body.append(
            f'<g class="rail-head" data-node="{_attr(node.record)}" data-sub="{_attr(sid)}"><a href="{_attr(node.href)}" aria-label="{_attr(said)}">{_title(said)}'
            + _rect(cx - rail_w / 2 + 2, 0, rail_w - 4, top - 10, "var(--surface)", rx=2)
            + svg_text([sid], cx, 10, size=12, weight="700", fill="var(--accent-strong)")
            + svg_text(lines, cx, 26 + (len(lines) - 1) * 7, size=11, weight="600")
            + "</a></g>"
        )
        home_y = rows_at[layer_of[sid]][0] + rows_at[layer_of[sid]][1] / 2
        body.append(_rect(cx - 6, home_y - 6, 12, 12, "var(--accent-strong)", rx=1))
        for layer, others in stops[k].items():
            cy = rows_at[layer][0] + rows_at[layer][1] / 2
            subs = " ".join(sorted({sid, *others}))
            said = f"{sid} and {names.get(layer, layer)}: {_plural(len(others), 'boundary', 'boundaries')}"
            body.append(
                f'<g class="rail-stop" data-node="stop:{_attr(sid)}:{_attr(layer)}" data-subs="{_attr(subs)}">{_title(said)}'
                f'<circle cx="{_n(cx)}" cy="{_n(cy)}" r="11" fill="var(--surface)" stroke="var(--accent-strong)" stroke-width="2"/>'
                + svg_text([str(len(others))], cx, cy, size=12, weight="700")
                + "</g>"
            )
    # The tiles last, over everything.
    for r in figure:
        if r.sid not in tiles:
            continue
        x, ty, w, h, words = tiles[r.sid]
        node = next(n for n in diagram.nodes if n.record == f"tile:{r.sid}")
        rail = " Drawn as a rail." if any(sid == r.sid for sid, _c in hubs.rails) else ""
        said = f"{r.sid} {r.name}: {r.holdings.read + r.holdings.changed} of {r.holdings.to_read} files read, {_open_words(r.holdings)}.{rail}"
        body.append(
            f'<g class="map-tile" data-node="{_attr(node.record)}" data-sub="{_attr(r.sid)}">'
            f'<a href="{_attr(node.href)}" aria-label="{_attr(said)}">{_title(said)}' + "".join(_tile_parts(r, x, ty, w, h, words)) + "</a></g>"
        )
    legend = [("var(--surface)", "var(--rule-strong)", "Subsystem"), ("var(--rule-strong)", "", "Bar: share of its files read")]
    if any(r.holdings.open for r in figure):
        legend.insert(1, ("color-mix(in srgb, var(--severity-medium) 16%, var(--surface))", "var(--severity-medium)", "Open findings, edged by the most severe"))
    if hubs.rails:
        legend.append(("var(--accent-strong)", "", "Rail, and the layer it sits in"))
    parts, used = _legend(legend, 0, height + 4, width)
    body += parts
    description = (
        f"{len(figure)} subsystems in {len(rows_at)} layers; {_plural(len(hubs.rails), 'subsystem')} drawn as rails,"
        f" the other boundaries between layers bundled by layer: {diagram.caption}"
    )
    return svg_root(diagram, height + used + 10, description, body, width)


def plan_display(names: dict[str, str], layer: str) -> str:
    return names.get(layer, layer) or "no layer"


def _fit(text: str, chars: int) -> str:
    """Text cut at a word to at most `chars` characters, with an ellipsis when cut."""

    if len(text) <= chars:
        return text
    cut = text[: max(chars - 1, 1)].rsplit(" ", 1)[0].rstrip(",;:")
    return (cut or text[: max(chars - 1, 1)]) + "…"


DRAWERS: dict[str, Callable[[Diagram], str]] = {
    KIND_MATRIX: _draw_matrix,
    KIND_SQUARES: _draw_squares,
    KIND_DOTS: _draw_dots,
    KIND_LAYER_MAP: _draw_layer_map,
    KIND_HUBS: _draw_hubs,
}


# ---------------------------------------------------------------------------
# The overview's bars, open findings and ledger.
# ---------------------------------------------------------------------------


def survey_sources(conn: sqlite3.Connection) -> dict[str, Any]:
    """What every survey figure is read from, for the pages' source hashes."""

    plan = layer_plan(conn)
    held = holdings(conn)
    return {
        "layers": [list(plan.layers), plan.principle, sorted(plan.labels.items())],
        "holdings": sorted((sid, repr(h)) for sid, h in held.items()),
        "seams": [[str(s["id"]), str(s["party_a"]), str(s["party_b"]), _owner(s)] for s in surveyed_seams(conn)],
    }


def overview_wholes(conn: sqlite3.Connection) -> tuple[Whole, ...]:
    """Files read, findings, boundaries and decisions, each against its whole."""

    held = holdings(conn)
    plan = layer_plan(conn)
    inside = [held.get(sid, Holdings()) for sid in plan.order()]
    read = sum(h.read for h in inside)
    changed = sum(h.changed for h in inside)
    unread = sum(h.unread for h in inside)
    excluded = sum(h.excluded for h in inside)
    words = f"of {read + changed + unread} read"
    if changed:
        words += f"; {changed} changed since"
    if excluded:
        words += f"; {excluded} more excluded"
    wholes = [
        Whole("Files read", str(read + changed), words, "files.html",
              (("Read", read, "read"), ("Changed since read", changed, "changed"), ("Not yet read", unread, "hollow"))),
    ]
    by_sev = {sev: sum(dict(h.open_by_severity).get(sev, 0) for h in inside) for sev in SEVERITIES}
    opened = sum(by_sev.values())
    repaired = sum(h.repaired for h in inside)
    wholes.append(
        Whole("Findings", str(opened), f"open, {repaired} repaired", "findings.html",
              (("Repaired", repaired, "read"), *((f"Open, {_SEVERITY_LABELS.get(s, s).lower()}", by_sev[s], s.lower()) for s in SEVERITIES)))
    )
    seams = surveyed_seams(conn)
    ids = {str(s["id"]) for s in seams}
    both = 0
    if table_exists(conn, "seam_assessability"):
        both = sum(1 for r in rows(conn, "SELECT seam_id, assessable FROM seam_assessability") if str(r["seam_id"]) in ids and int(r["assessable"] or 0))
    wholes.append(
        Whole("Boundaries", str(both), f"of {len(seams)} assessable from both sides", "seams.html",
              (("Assessable from both sides", both, "read"), ("Not yet", len(seams) - both, "hollow")))
    )
    open_q = settled = 0
    if table_exists(conn, "open_questions"):
        for r in rows(conn, "SELECT COALESCE(resolution,'open') AS r, COUNT(*) AS n FROM open_questions GROUP BY 1"):
            if r["r"] == "open":
                open_q += int(r["n"])
            else:
                settled += int(r["n"])
    wholes.append(
        Whole("Decisions open", str(open_q), f"open, {settled} settled", "open-questions.html",
              (("Settled", settled, "read"), ("Open", open_q, "hollow")))
    )
    return tuple(wholes)


def open_findings(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Open findings inside the survey, most severe first, with the subsystem's name."""

    if not table_exists(conn, "finding_state_current"):
        return []
    plan = layer_plan(conn)
    order = {s: i for i, s in enumerate(SEVERITIES)}
    found = [
        dict(f) | {"subsystem_name": plan.names.get(str(f["subsystem_id"]), str(f["subsystem_id"]))}
        for f in rows(
            conn,
            "SELECT f.finding_id, v.subsystem_id, f.severity, f.symptom"
            "  FROM finding_state_current v JOIN findings f ON f.finding_id = v.finding_id"
            " WHERE v.resolution_state = 'open' ORDER BY f.finding_id",
        )
        if str(f["subsystem_id"]) in plan.names
    ]
    found.sort(key=lambda f: (order.get(str(f["severity"]).upper(), 9), str(f["subsystem_id"]), str(f["finding_id"])))
    return found


def ledger_rows(conn: sqlite3.Connection, purposes: dict[str, Inlines | None]) -> tuple[LedgerRow, ...]:
    plan = layer_plan(conn)
    figure = figure_rows(conn, plan)
    partners: dict[str, dict[str, int]] = {}
    for s in surveyed_seams(conn):
        a, b = str(s["party_a"]), str(s["party_b"])
        partners.setdefault(a, {})[b] = partners.get(a, {}).get(b, 0) + 1
        partners.setdefault(b, {})[a] = partners.get(b, {}).get(a, 0) + 1
    out = []
    for i, r in enumerate(figure):
        with_ = partners.get(r.sid, {})
        n = sum(with_.values())
        said = (
            f"{n}, with " + ", ".join(f"{o}" + (f" ({k})" if k > 1 else "") for o, k in sorted(with_.items()))
            if n else "none recorded"
        )
        h = r.holdings
        out.append(
            LedgerRow(
                r.sid, r.name, r.href, r.layer, plan.display(r.layer), i, purposes.get(r.sid),
                h.read, h.changed, h.unread, h.excluded, h.open_by_severity, h.repaired, n, said,
            )
        )
    return tuple(out)
