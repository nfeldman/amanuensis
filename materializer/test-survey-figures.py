#!/usr/bin/env python3
"""GATE SF1 — the survey figures and the overview (design/index-visualizations,
placement settled with the owner 2026-12-03 and confirmed 2026-12-04).

Turns red when:

  - with no layer order recorded, the rows are not in ownership order (a layer
    that owns what another uses is drawn below it), or the page does not say
    that no order is recorded;
  - with an order recorded, the rows are not in that order, a recorded tile
    label is not drawn, or the page does not name the recorded principle;
  - `seams.html` does not draw one matrix cell per directed pair of subsystems
    that share a boundary;
  - `files.html` does not draw one square per file the survey means to read
    (read, changed since read, not yet read), or draws an excluded file;
  - `findings.html` does not draw one dot per open or repaired finding, draws a
    ruled-out one, or a dot does not link to its finding;
  - `architecture.html` keeps "Recorded boundaries" or "Seam topology", or its
    layer map does not draw one tile per subsystem and one hidden line per
    boundary;
  - `architecture.html` does not open with the layer map and the runtime boundary
    map, before the account of how the parts fit together; does not fold each
    section under its heading, remembered; does not draw the recorded dependencies twice,
    as a matrix (one cell per ordered pair) and a layered graph (one box per
    subsystem, one arrow per dependency, an arrow that passes a layer drawn
    through it), in one switchable group; or does not fold the full list of
    dependencies and the runtime boundary cards;
  - the runtime boundary map does not draw each runtime once and one arrow per
    boundary, writes a mechanism nowhere in the drawing, does not dash the
    imported boundary, run an arrow through the columns it passes, or set a pair
    nothing else touches apart; or the imported sentence is not after the cards;
  - the overview is not, in order: the purpose, the revision line, the four
    bars, the open findings most severe first, the map in a disclosure that is
    open and remembered, the ledger with one row per subsystem in layer order,
    and the list of pages; or the map does not state its rail rule or draw the
    busiest subsystem as a rail;
  - the publish's read-back is not green;
  - `site.js` lacks the remembered disclosure, the ledger ordering, the tile
    selection, the switch between views or pointing at a graph's box, or CI does
    not run this gate.

Prints one last line: `GATE SF1 GREEN` (exit 0) or `GATE SF1 RED: <reason>`.
Reads no real store.
"""

from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
SCHEMA = REPO / "mcp-server" / "src" / "schema.sql"
CI_FILE = REPO / ".github" / "workflows" / "test.yml"
SITE_JS = ROOT / "amanuensis_materializer" / "site" / "site.js"
SHA = "cccccccccccc3333cccccccccccc3333cccccccc"

FAILURES: list[str] = []


def check(label: str, fn: Callable[[], str | None]) -> None:
    try:
        reason = fn()
    except Exception as exc:  # the gate must survive any absent deliverable
        reason = f"raised while checking — {exc!r}"
    if reason:
        FAILURES.append(f"{label}: {reason}")
        print(f"  FAIL {label}: {reason}")
    else:
        print(f"  ok   {label}")


# Layers: web uses what logic owns, logic uses what data owns. Alphabetical
# order (data, logic, web) is the reverse of ownership order (web, logic, data).
SUBSYSTEMS = (
    ("W-01", "Request handlers and routing", "mapped", "web"),
    ("W-02", "Session cookies", "mapped", "web"),
    ("L-01", "Pricing rules", "mapped", "logic"),
    ("D-01", "Order tables", "mapped", "data"),
    ("X-01", "Loose scripts", "scoping", None),
)
# id, shared object, party a, party b, owner
SEAMS = (
    ("SM-1", "price quote", "W-01", "L-01", "L-01"),
    ("SM-2", "orders table", "L-01", "D-01", "D-01"),
    ("SM-3", "sessions table", "W-02", "D-01", "D-01"),
    ("SM-4", "request context", "W-01", "W-02", None),
    ("SM-5", "discount codes", "L-01", "W-02", "L-01"),
    ("SM-6", "price export", "L-01", "X-01", "L-01"),
)
# from, to, relationship, strength. W-01 to D-01 passes the logic layer; W-01
# and W-02 share a layer; L-01 to W-02 points up.
XREFS = (
    ("W-01", "L-01", "dependency", "confirmed"),
    ("W-01", "D-01", "data-flow", "observed"),
    ("W-01", "W-02", "dependency", "confirmed"),
    ("L-01", "D-01", "dependency", "confirmed"),
    ("L-01", "D-01", "data-flow", "confirmed"),
    ("L-01", "W-02", "mirrors", "observed"),
)
#: Runtime boundaries: a fan-out from the web server, a boundary that passes two
#: columns (web server to Postgres, past the queue and the worker), one imported, and
#: a pair nothing else touches, drawn as a group of its own.
RUNTIME = (
    ("Browser", "", "Web server", "HTTPS", "recorded"),
    ("Web server", "TypeScript", "Postgres", "SQL over TCP", "imported"),
    ("Worker", "Go", "Postgres", "SQL over TCP", "recorded"),
    ("Web server", "TypeScript", "Queue", "AMQP publish", "recorded"),
    ("Queue", "", "Worker", "AMQP delivery", "recorded"),
    ("Cron", "", "Mailer", "SMTP", "recorded"),
)
# subsystem, path, classification, stale
FILES = (
    ("W-01", "web/a.ts", "examined", 0),
    ("W-01", "web/b.ts", "examined", 1),
    ("W-01", "web/c.ts", "candidate", 0),
    ("W-01", "web/d.min.js", "generated-ignore", 0),
    ("L-01", "logic/l.ts", "examined", 0),
)
# id, subsystem, severity, status
FINDINGS = (
    ("W01-1", "W-01", "HIGH", "confirmed-bug"),
    ("W01-2", "W-01", "LOW", "fixed"),
    ("W01-3", "W-01", "MEDIUM", "ruled-out"),
    ("D01-1", "D-01", "CRITICAL", "confirmed-bug"),
)


def seed(storage: Path, *, order: bool = False) -> None:
    db = sqlite3.connect(storage / "memory.db")
    db.executescript(SCHEMA.read_text())
    db.execute(
        "INSERT INTO git_state (repo_id, canonical_branch, onboarding_sha, last_checked_sha, last_checked_at)"
        " VALUES ('default', 'main', ?, ?, '2026-12-01T12:00:00Z')",
        (SHA, SHA),
    )
    db.execute("INSERT INTO sessions (session_id, intent) VALUES ('sf1', 'fixture')")
    db.executemany("INSERT INTO subsystems (id, name, status, layer) VALUES (?, ?, ?, ?)", SUBSYSTEMS)
    db.executemany(
        "INSERT INTO seams (id, shared_object, party_a, party_b, schema_owner) VALUES (?, ?, ?, ?, ?)", SEAMS
    )
    db.executemany(
        "INSERT INTO file_ledger (subsystem_id, file_path, classification, stale, ref_sha) VALUES (?, ?, ?, ?, ?)",
        [(*f, SHA) for f in FILES],
    )
    db.executemany(
        "INSERT INTO findings (finding_id, subsystem_id, severity, status, symptom, root_cause)"
        " VALUES (?, ?, ?, ?, ?, 'a cause')",
        [(*f, f"The symptom of {f[0]}. More detail.") for f in FINDINGS],
    )
    db.executemany(
        "INSERT INTO xrefs (from_id, to_id, relationship, strength, context) VALUES (?, ?, ?, ?, 'a reason')", XREFS
    )
    db.executemany(
        "INSERT INTO runtime_boundaries (from_runtime, from_language, to_runtime, mechanism, origin, ref_sha, session_id)"
        " VALUES (?, ?, ?, ?, ?, ?, 'sf1')",
        [(*r, SHA) for r in RUNTIME],
    )
    if order:
        db.execute(
            "INSERT INTO layer_orders (principle, reason, considered, layers, labels, ref_sha, session_id)"
            " VALUES (?, ?, ?, ?, ?, ?, 'sf1')",
            (
                "data first, as a newcomer reads the schema before the handlers",
                "The tables explain the rest.",
                json.dumps([{"principle": "request flow", "verdict": "Starts too far from the data."}]),
                json.dumps([{"layer": "data", "name": "Storage"}, {"layer": "web", "name": "Web"}]),
                json.dumps([{"subsystem_id": "W-01", "label": "Handlers"}]),
                SHA,
            ),
        )
    db.commit()
    db.close()


def publish(storage: Path) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "materialize.py"), "--storage", str(storage)],
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    try:
        summary = json.loads(lines[-1]) if lines else {}
    except json.JSONDecodeError:
        summary = {}
    summary["_stderr"] = proc.stderr[-400:]
    return summary


def figure(page: str, kind: str) -> str:
    found = re.search(rf'<figure class="diagram" data-diagram="{kind}".*?</figure>', page, re.S)
    return found.group(0) if found else ""


def nodes(fragment: str, prefix: str) -> list[str]:
    return re.findall(rf'data-node="({re.escape(prefix)}[^"]*)"', fragment)


def layer_rows(fragment: str) -> list[str]:
    """The layer names a map draws, top first: each row's bold heading text."""

    return re.findall(r'font-size="13" font-weight="700" fill="var\(--text\)">([^<]+)<tspan', fragment)


def main() -> int:
    print("GATE SF1 — the survey figures and the overview")
    with tempfile.TemporaryDirectory(prefix="sf1-") as tmp:
        plain, ordered = Path(tmp) / "plain", Path(tmp) / "ordered"
        for storage in (plain, ordered):
            storage.mkdir()
        seed(plain)
        seed(ordered, order=True)
        result, result_ordered = publish(plain), publish(ordered)
        docs, docs_ordered = plain / "docs", ordered / "docs"

        def page(name: str, where: Path = docs) -> str:
            return (where / name).read_text()

        check("SF1.0 the publish succeeds and its read-back is green", lambda: None if result.get("ok") and result.get("readback", {}).get("ok") else f"{json.dumps(result.get('readback', {}).get('mismatches', [])[:3])} {result.get('_stderr', '')}")
        check("SF1.0b the ordered publish succeeds and its read-back is green", lambda: None if result_ordered.get("ok") and result_ordered.get("readback", {}).get("ok") else f"{json.dumps(result_ordered.get('readback', {}).get('mismatches', [])[:3])} {result_ordered.get('_stderr', '')}")

        def fallback_order() -> str | None:
            drawn = layer_rows(figure(page("architecture.html"), "layer-map"))
            if drawn != ["Web", "Logic", "Data", "No layer recorded"]:
                return f"rows {drawn}"
            return None if "No layer order is recorded for this codebase" in page("architecture.html") else "the page does not say no order is recorded"

        check("SF1.1 with no order recorded, layers are in ownership order and the page says so", fallback_order)

        def recorded_order() -> str | None:
            arch = page("architecture.html", docs_ordered)
            drawn = layer_rows(figure(arch, "layer-map"))
            if drawn != ["Storage", "Web", "Logic", "No layer recorded"]:
                return f"rows {drawn}"
            if ">Handlers<" not in figure(arch, "layer-map"):
                return "the recorded tile label is not drawn"
            return None if "Layers follow data first" in arch and "Logic is not in that order" in arch else "the principle or the unordered layer is not named"

        check("SF1.2 a recorded order and tile label are drawn, and the principle is named", recorded_order)

        def matrix() -> str | None:
            cells = nodes(figure(page("seams.html"), "boundary-matrix"), "pair:")
            pairs = {frozenset((a, b)) for _i, _o, a, b, _w in SEAMS}
            return None if len(cells) == 2 * len(pairs) == len(set(cells)) else f"{len(cells)} cells for {len(pairs)} pairs"

        check("SF1.3 the matrix draws one cell per directed pair", matrix)

        def squares() -> str | None:
            fig = figure(page("files.html"), "file-squares")
            titles = re.findall(r"<rect [^>]*><title>([^<]+)</title></rect>", fig)
            wanted = sorted(p for _s, p, c, _st in FILES if c in ("examined", "candidate"))
            return None if sorted(titles) == wanted else f"squares {sorted(titles)}, wanted {wanted}"

        check("SF1.4 one square per file to read, none for an excluded file", squares)

        def dots() -> str | None:
            fig = figure(page("findings.html"), "finding-dots")
            drawn = sorted(n.split(":", 1)[1] for n in nodes(fig, "finding:"))
            if drawn != ["D01-1", "W01-1", "W01-2"]:
                return f"dots {drawn}"
            for fid in drawn:
                if f'href="#{fid.lower()}"' not in fig:
                    return f"{fid} does not link to its finding"
            return None

        check("SF1.5 one dot per open or repaired finding, each linked; none ruled out", dots)

        def architecture() -> str | None:
            arch = page("architecture.html")
            for gone in ("Recorded boundaries", "Seam topology"):
                if re.search(rf"<h2[^>]*>{gone}</h2>", arch):
                    return f'"{gone}" is still a section'
            fig = figure(arch, "layer-map")
            tiles = sorted(n.split(":", 1)[1] for n in nodes(fig, "tile:"))
            if tiles != sorted(s[0] for s in SUBSYSTEMS):
                return f"tiles {tiles}"
            lines = sorted(re.findall(r'<path class="seam-path" data-edge="seam:([^"]+)"', fig))
            return None if lines == sorted(s[0] for s in SEAMS) else f"boundary lines {lines}"

        check("SF1.6 the layer map replaces the two sections, a tile per subsystem and a line per boundary", architecture)

        def overview() -> str | None:
            index = page("index.html")
            marks = [
                ("purpose", index.find("<main")),
                ("revision", index.find('class="overview-revision"')),
                ("bars", index.find('class="wholes"')),
                ("open findings", index.find("Open findings, critical first")),
                ("map", index.find('<details class="map-disclosure" open data-remember="overview-map">')),
                ("ledger", index.find("data-ledger")),
                ("pages", index.find("About this survey</a>: how far the survey got")),
            ]
            missing = [name for name, at in marks if at < 0]
            if missing:
                return f"missing: {', '.join(missing)}"
            ats = [at for _name, at in marks]
            if ats != sorted(ats):
                return f"out of order: {[name for name, _at in sorted(marks, key=lambda m: m[1])]}"
            if index.find(">D01-1<") > index.find(">W01-1<"):
                return "the critical finding is not named first"
            rows = re.findall(r'<details class="ledger-row" data-sub="([^"]+)"', index)
            if rows != ["W-01", "W-02", "L-01", "D-01", "X-01"]:
                return f"ledger rows {rows}"
            hubs = figure(index, "hubs-and-bundles")
            if "rail:L-01" not in hubs:
                return "L-01, on four boundaries between layers, is not a rail"
            return None if "A subsystem qualifies when it takes part in at least 4 of the boundaries between layers" in index else "the rail rule is not stated"

        check("SF1.7 the overview holds its parts in the settled order", overview)

        def dependencies() -> str | None:
            arch = page("architecture.html")
            heads = re.findall(r'<h2 id="([^"]+)"', arch)
            want = ["layer-map", "runtime-boundary-map", "how-the-parts-fit-together", "subsystem-dependency-graph", "staleness-map"]
            if heads != want:
                return f"sections {heads}"
            for slug in want:
                fold = f'<details class="section-fold" open data-remember="architecture.{slug}"><summary><h2 id="{slug}"'
                if fold not in arch:
                    return f"the {slug} section does not fold under its heading"
            views = re.search(r'<div class="figure-views" data-views="dependencies">.*?</figure>\s*</div>\s*</div>', arch, re.S)
            if not views:
                return "the matrix and the graph are not one switchable group"
            group = views.group(0)
            labels = re.findall(r'data-view="([^"]+)"', group)
            if labels != ["Matrix", "Graph"]:
                return f"views {labels}"
            cells = sorted(nodes(figure(arch, "dependency-matrix"), "xref:"))
            pairs = sorted({f"xref:{a}:{b}" for a, b, _r, _s in XREFS})
            if cells != pairs:
                return f"matrix cells {cells}, wanted {pairs}"
            graph = figure(arch, "dependency-graph")
            boxes = sorted(n.split(":", 1)[1] for n in nodes(graph, "tile:"))
            if boxes != sorted(s[0] for s in SUBSYSTEMS):
                return f"graph boxes {boxes}"
            arrows = sorted(re.findall(r'<path class="dep-edge" data-edge="xref:([^"]+)"', graph))
            if arrows != sorted(f"{a}:{b}:{r}" for a, b, r, _s in XREFS):
                return f"graph arrows {arrows}"
            passing = re.search(r'data-edge="xref:W-01:D-01:data-flow"[^>]* d="([^"]+)"', graph)
            if not passing or " L " not in passing.group(1):
                return "the arrow from W-01 to D-01 does not run through the logic layer"
            if not re.search(r'<details class="dependency-list-disclosure"><summary>The 6 dependencies in full</summary>', arch):
                return "the full list of dependencies is not folded"
            if not re.search(r'<details class="runtime-details-disclosure"><summary>The 6 boundaries in full</summary>', arch):
                return "the runtime boundary cards are not folded"
            return None

        check("SF1.10 architecture opens with the layer map and draws the dependencies as a matrix and a graph", dependencies)

        def runtime() -> str | None:
            arch = page("architecture.html")
            svg = re.search(r'<svg class="runtime-boundary-svg".*?</svg>', arch, re.S)
            if not svg:
                return "no runtime drawing"
            drawn = svg.group(0)
            boxes = re.findall(r'<rect class="runtime-svg-node" data-node="runtime:([^"]+)"', drawn)
            names = {r[0] for r in RUNTIME} | {r[2] for r in RUNTIME}
            if sorted(boxes) != sorted(names):
                return f"runtime boxes {sorted(boxes)}, wanted each of {sorted(names)} once"
            paths = re.findall(r'<path class="runtime-svg-edge([^"]*)" data-edge="runtime-boundary:\d+" d="([^"]+)"', drawn)
            if len(paths) != len(RUNTIME) or len(re.findall(r"<path\b", drawn)) != len(RUNTIME):
                return f"{len(paths)} runtime arrows, wanted one per boundary ({len(RUNTIME)})"
            if [extra.strip() for extra, _d in paths] != ["runtime-svg-imported" if r[4] == "imported" else "" for r in RUNTIME]:
                return "the imported boundary is not the one dashed arrow"
            if " L " not in paths[1][1]:
                return "the arrow from the web server to Postgres does not pass the queue's and the worker's columns"
            for _source, _language, _target, mechanism, _origin in RUNTIME:
                if f">{mechanism}</tspan>" not in drawn:
                    return f"the mechanism {mechanism!r} is not written in the drawing"
            if 'class="runtime-svg-group-rule"' not in drawn:
                return "the cron and mailer pair is not drawn as a group of its own"
            fold = re.search(r'<details class="runtime-details-disclosure">.*?</details>', arch, re.S)
            if not fold or not re.search(r'</article></div><p class="runtime-imported-note">Imported from the onboarding report', fold.group(0)):
                return "the imported sentence is not printed after the cards, in the fold"
            return None

        check("SF1.11 the runtime boundary map draws each runtime once and an arrow per boundary", runtime)

        def script() -> str | None:
            js = SITE_JS.read_text()
            for needle in ("details[data-remember]", "[data-ledger]", "is-selecting", "[data-views]", "pointerover"):
                if needle not in js:
                    return f"site.js lacks {needle}"
            return None

        check("SF1.8 site.js remembers the disclosure, orders the ledger, selects tiles and switches views", script)
        check(
            "SF1.9 CI runs this gate",
            lambda: None if "python3 test-survey-figures.py" in CI_FILE.read_text() else "not in test.yml",
        )

    if FAILURES:
        print(f"GATE SF1 RED: {FAILURES[0]}"[:400])
        return 1
    print("GATE SF1 GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
