"""The runtime boundary map as a graph: each runtime drawn once, an arrow per boundary.

The recorded boundaries were drawn a row each, so a runtime with eight
boundaries was drawn eight times (owner, 2026-12-05). Here each runtime or
target is one box, and each boundary is one arrow from the box that starts it
to the box it reaches, landing on a line inside that box that names the
mechanism. Boxes stand in columns, left to right, the way the boundaries run;
runtimes the boundaries do not connect are separate groups, stacked below the
largest. The column order inside a group is chosen to cut crossings, as the
dependency graph's rows are (`layered_order`).

The read-back counts the drawing: one `<rect class="runtime-svg-node">` per
runtime, marked `runtime:<name>`, and one `<path>` per boundary, marked with
its record. Nothing else here is a `<line>` or a `<path>`.
"""

from __future__ import annotations

import textwrap
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from html import escape

from .diagrams import _n
from .page import RuntimeRow
from .survey_figures import _crossings, layered_order

BOX_W = 184.0
CURVE_W = 84.0
MARGIN = 8.0
NAME_CHARS = 23
MECHANISM_CHARS = 25
GROUP_GAP = 30.0
BOX_GAP = 16.0
WAYPOINT_H = 8.0


def _wrap(text: str, width: int) -> list[str]:
    """Lines of at most `width` characters; a longer word, such as a path, breaks after a slash or hyphen."""

    words: list[str] = []
    for word in (" ".join(text.split()) or "Not recorded").split(" "):
        while len(word) > width:
            cut = max(word.rfind("/", 0, width), word.rfind("-", 0, width))
            cut = cut + 1 if cut > 0 else width
            words.append(word[:cut])
            word = word[cut:]
        words.append(word)
    return textwrap.wrap(" ".join(words), width=width, break_long_words=True, break_on_hyphens=False) or [text]


def _text(lines: Sequence[str], x: float, baseline: float, lead: float, css: str, anchor: str = "start") -> str:
    spans = "".join(
        f'<tspan x="{_n(x)}" y="{_n(baseline + i * lead)}">{escape(line, quote=False)}</tspan>'
        for i, line in enumerate(lines)
    )
    return f'<text class="{css}" x="{_n(x)}" y="{_n(baseline)}" text-anchor="{anchor}">{spans}</text>'


@dataclass
class _Box:
    name: str
    title: list[str]
    language: list[str] = field(default_factory=list)
    # The edges that arrive here, by index, in the order their lines are printed.
    incoming: list[int] = field(default_factory=list)
    column: int = 0
    group: int = 0
    x: float = 0.0
    y: float = 0.0
    height: float = 0.0
    # Where each arriving edge lands, by edge index.
    ports: dict[int, float] = field(default_factory=dict)


def _ranks(names: Sequence[str], edges: Sequence[tuple[str, str]]) -> tuple[dict[str, int], set[int]]:
    """A column per runtime, and the edges that run back against the columns.

    A depth-first walk in the order the runtimes were first recorded marks the
    edges that close a cycle; the rest are ranked by their longest path from a
    runtime nothing reaches. A runtime that only starts boundaries is then moved
    right, to sit just before the nearest box it reaches.
    """

    out: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for k, (a, b) in enumerate(edges):
        out[a].append((k, b))
    back: set[int] = set()
    state: dict[str, int] = {}

    def visit(start: str) -> None:
        stack = [(start, iter(out[start]))]
        state[start] = 1
        while stack:
            node, it = stack[-1]
            step = next(it, None)
            if step is None:
                state[node] = 2
                stack.pop()
                continue
            k, nxt = step
            if state.get(nxt) == 1:
                back.add(k)
            elif nxt not in state:
                state[nxt] = 1
                stack.append((nxt, iter(out[nxt])))

    for name in names:
        if name not in state:
            visit(name)
    forward = [(a, b) for k, (a, b) in enumerate(edges) if k not in back and a != b]
    rank = dict.fromkeys(names, 0)
    for _ in names:  # longest path; at most one pass per runtime
        moved = False
        for a, b in forward:
            if rank[b] < rank[a] + 1:
                rank[b] = rank[a] + 1
                moved = True
        if not moved:
            break
    reached = {b for _a, b in forward}
    for _ in names:
        moved = False
        for name in names:
            if name in reached:
                continue
            ahead = [rank[b] for a, b in forward if a == name]
            if ahead and rank[name] < min(ahead) - 1:
                rank[name] = min(ahead) - 1
                moved = True
        if not moved:
            break
    return rank, back


def _groups(names: Sequence[str], edges: Sequence[tuple[str, str]]) -> dict[str, int]:
    """The connected groups of runtimes, largest first, then in the order they were recorded."""

    parent = {name: name for name in names}

    def find(name: str) -> str:
        while parent[name] != name:
            parent[name] = parent[parent[name]]
            name = parent[name]
        return name

    for a, b in edges:
        parent[find(a)] = find(b)
    members: dict[str, list[str]] = defaultdict(list)
    for name in names:
        members[find(name)].append(name)
    ordered = sorted(members.values(), key=lambda group: (-len(group), names.index(group[0])))
    return {name: g for g, group in enumerate(ordered) for name in group}


def _settle(columns: list[list[str]], segments: Sequence[tuple[str, str]]) -> list[list[str]]:
    """Each column moved toward its neighbours where that adds no crossing.

    `layered_order` keeps the first of several orders with equally few crossings,
    so an arrow's waypoint, added last, can stay at the foot of its column with a
    box it never touches between it and where it goes. One pass each way sorts a
    column by the mean place of its neighbours in the next and the last.
    """

    nexts: dict[str, list[str]] = defaultdict(list)
    for a, b in segments:
        nexts[a].append(b)
        nexts[b].append(a)
    best = [list(items) for items in columns]
    fewest = _crossings(best, segments)
    for order in (range(len(best) - 2, -1, -1), range(1, len(best))):
        for c in order:
            share = {
                item: (i + 0.5) / len(items)
                for near in (c - 1, c + 1)
                if 0 <= near < len(best)
                for items in (best[near],)
                for i, item in enumerate(items)
            }
            mine = {item: (i + 0.5) / len(best[c]) for i, item in enumerate(best[c])}

            def key(item: str, share: dict[str, float] = share, mine: dict[str, float] = mine) -> tuple[float, float]:
                found = [share[x] for x in nexts[item] if x in share]
                mean = sum(found) / len(found) if found else mine[item]
                # A waypoint has no place of its own to keep: on a tie it goes where its neighbours are.
                return (mean, mean if item.startswith("~") else mine[item])

            trial = [list(items) for items in best]
            trial[c] = sorted(best[c], key=key)
            count = _crossings(trial, segments)
            if count <= fewest:
                best, fewest = trial, count
    return best


def runtime_graph(rows: Sequence[RuntimeRow]) -> tuple[str, float, float]:
    """The drawing's parts, its width and its height."""

    names: list[str] = []
    boxes: dict[str, _Box] = {}

    def box(name: str, words: str) -> None:
        if name not in boxes:
            names.append(name)
            boxes[name] = _Box(name, _wrap(words, NAME_CHARS))

    for row in rows:
        box(row.source_node, row.source.plain)
        box(row.target_node, row.target.plain)
        language = row.language.plain.strip()
        if language and not boxes[row.source_node].language:
            boxes[row.source_node].language = _wrap(language, 30)
    edges = [(row.source_node, row.target_node) for row in rows]
    mechanisms = [_wrap(row.mechanism.plain, MECHANISM_CHARS) for row in rows]
    rank, back = _ranks(names, edges)
    group_of = _groups(names, edges)

    # Each group's columns, with a waypoint where an arrow passes a column.
    ngroups = max(group_of.values(), default=-1) + 1
    columns: list[list[list[str]]] = []
    chains: list[list[str]] = []
    for g in range(ngroups):
        members = [name for name in names if group_of[name] == g]
        low = min(rank[name] for name in members)
        width = max(rank[name] for name in members) - low + 1
        cols: list[list[str]] = [[] for _ in range(width)]
        for name in members:
            boxes[name].column, boxes[name].group = rank[name] - low, g
            cols[rank[name] - low].append(name)
        columns.append(cols)
    for k, (a, b) in enumerate(edges):
        chain = [a]
        ca, cb = boxes[a].column, boxes[b].column
        if k not in back and cb - ca > 1:
            for c in range(ca + 1, cb):
                waypoint = f"~{k}:{c}"
                columns[boxes[a].group][c].append(waypoint)
                chain.append(waypoint)
        chain.append(b)
        chains.append(chain)
    for g, cols in enumerate(columns):
        segments = [
            (x, y)
            for k, chain in enumerate(chains)
            if k not in back and boxes[chain[0]].group == g and chain[0] != chain[-1]
            for x, y in zip(chain, chain[1:], strict=False)
        ]
        columns[g] = _settle(layered_order(cols, segments), segments)

    # Heights: the name, the language, then a line block per arriving boundary.
    for k, (_a, b) in enumerate(edges):
        boxes[b].incoming.append(k)

    def head(target: _Box) -> float:
        return 12 + 17 * len(target.title) + (15 * len(target.language) + 2 if target.language else 0)

    for target in boxes.values():
        target.height = max(
            40.0, head(target) + sum(13 * len(mechanisms[k]) + 9 for k in target.incoming) + (6 if target.incoming else 4)
        )

    # Positions: columns side by side, each centred in its group's band.
    def column_x(c: int) -> float:
        return MARGIN + c * (BOX_W + CURVE_W)

    def item_height(item: str) -> float:
        return WAYPOINT_H if item.startswith("~") else boxes[item].height

    def stack(items: Sequence[str]) -> float:
        return sum(item_height(item) for item in items) + BOX_GAP * max(len(items) - 1, 0)

    waypoint_y: dict[str, float] = {}
    top = MARGIN
    bands: list[tuple[float, float]] = []
    for cols in columns:
        band = max(stack(items) for items in cols)
        for c, items in enumerate(cols):
            y = top + (band - stack(items)) / 2
            for item in items:
                if item.startswith("~"):
                    waypoint_y[item] = y + WAYPOINT_H / 2
                else:
                    boxes[item].x, boxes[item].y = column_x(c), y
                y += item_height(item) + BOX_GAP
        bands.append((top, band))
        top += band + GROUP_GAP
    height = top - GROUP_GAP + MARGIN
    ncols = max(len(cols) for cols in columns)
    width = 2 * MARGIN + ncols * BOX_W + (ncols - 1) * CURVE_W

    def entry_y(k: int) -> float:
        chain = chains[k]
        before = chain[-2]
        return waypoint_y[before] if before.startswith("~") else boxes[before].y + boxes[before].height / 2

    # Arriving lines, ordered by where their arrows come from, so fewer cross.
    for target in boxes.values():
        target.incoming.sort(key=lambda k: (entry_y(k), k))
        y = target.y + head(target) + 6
        for k in target.incoming:
            target.ports[k] = y + 5
            y += 13 * len(mechanisms[k]) + 9
    # Leaving points, spread down the right side, ordered by where they go.
    leaving: dict[str, list[int]] = defaultdict(list)
    for k, (a, _b) in enumerate(edges):
        leaving[a].append(k)
    start_y: dict[int, float] = {}
    for name, ks in leaving.items():
        source = boxes[name]

        def toward(k: int) -> tuple[float, int]:
            nxt = chains[k][1]
            return (waypoint_y[nxt] if nxt.startswith("~") else boxes[nxt].ports[k], k)

        ks.sort(key=toward)
        for i, k in enumerate(ks):
            start_y[k] = source.y + source.height * (i + 1) / (len(ks) + 1)

    body: list[str] = []
    for g, (band_top, _band) in enumerate(bands):
        if g:
            body.append(
                f'<rect class="runtime-svg-group-rule" x="0" y="{_n(band_top - GROUP_GAP / 2)}" width="{_n(width)}" height="1"/>'
            )
    for k, row in enumerate(rows):
        a, b = boxes[row.source_node], boxes[row.target_node]
        said = f"{row.source.plain} → {row.target.plain}, by {row.mechanism.plain}"
        if row.imported:
            said += " (imported from the onboarding report, not tied to evidence)"
        dash = " runtime-svg-imported" if row.imported else ""
        mark = f' data-edge="{escape(row.record, quote=True)}"' if row.record else ""
        ty = b.ports[k]
        if a is b:
            right = a.x + BOX_W
            d = f"M {_n(right)} {_n(start_y[k])} C {_n(right + 36)} {_n(start_y[k])} {_n(right + 36)} {_n(ty)} {_n(right + 8)} {_n(ty)}"
            tip, pointing = (right, ty), -1
        elif k in back or b.column <= a.column:
            # Against the columns: out of the left side, into the target's right side.
            x0, y0, x1 = a.x, start_y[k], b.x + BOX_W + 8
            mid = (x0 + x1) / 2
            d = f"M {_n(x0)} {_n(y0)} C {_n(mid)} {_n(y0)} {_n(mid)} {_n(ty)} {_n(x1)} {_n(ty)}"
            tip, pointing = (b.x + BOX_W, ty), -1
        else:
            x, y = a.x + BOX_W, start_y[k]
            d = f"M {_n(x)} {_n(y)}"
            for item in chains[k][1:]:
                if item.startswith("~"):
                    nx, ny = column_x(int(item.rsplit(":", 1)[1])), waypoint_y[item]
                else:
                    nx, ny = b.x - 8, ty
                half = (nx - x) / 2
                d += f" C {_n(x + half)} {_n(y)} {_n(nx - half)} {_n(ny)} {_n(nx)} {_n(ny)}"
                if item.startswith("~"):
                    x, y = nx + BOX_W, ny
                    d += f" L {_n(x)} {_n(y)}"
            tip, pointing = (b.x, ty), 1
        body.append(
            f'<path class="runtime-svg-edge{dash}"{mark} d="{d}" fill="none"><title>{escape(said, quote=False)}</title></path>'
        )
        tx, tyy = tip
        back_x = tx - 8 * pointing
        body.append(
            f'<polygon class="runtime-svg-arrow{dash}" points="{_n(back_x)},{_n(tyy - 4)} {_n(back_x)},{_n(tyy + 4)} {_n(tx)},{_n(tyy)}"/>'
        )

    for name in names:
        node = boxes[name]
        body.append(
            f'<rect class="runtime-svg-node" data-node="runtime:{escape(name, quote=True)}" x="{_n(node.x)}" y="{_n(node.y)}"'
            f' width="{_n(BOX_W)}" height="{_n(node.height)}" rx="3"/>'
        )
        body.append(_text(node.title, node.x + 10, node.y + 19, 17, "runtime-svg-title"))
        if node.language:
            body.append(
                _text(node.language, node.x + 10, node.y + 14 + 17 * len(node.title), 15, "runtime-svg-language")
            )
        if node.incoming:
            rule_y = node.y + head(node) + 1
            body.append(
                f'<rect class="runtime-svg-rule" x="{_n(node.x + 1)}" y="{_n(rule_y)}" width="{_n(BOX_W - 2)}" height="1"/>'
            )
        for k in node.incoming:
            body.append(_text(mechanisms[k], node.x + 10, node.ports[k] + 4, 13, "runtime-svg-mechanism"))
    return "".join(body), width, height
