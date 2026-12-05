# amanuensis-materializer

Renders a navigable human-facing architectural conspectus from the
Amanuensis `memory.db`. Every page is built from the store; no prose file in the
storage directory is read, and only prose imported from an older store is still
parsed as Markdown. The output is HTML only.

The database is the agent's source of truth. The materialized docs are
the human's source of truth. Both exist; neither is a cache of the
other.

## What it produces

Under `<project-storage>/docs/`:

```
index.html              Overview: purpose, four bars, open findings, map of the parts, the parts
architecture.html       layer map, runtime boundary map, how the parts fit, dependencies, staleness
master-plan.html        Subsystems: the atlas, grouped by layer, with finding badges
files.html              every file in the survey, with the file squares
not-yet-surveyed.html   what the survey has not reached
seams.html              Boundaries: the boundary matrix, then each seam and its contract
vocabulary.html         Glossary: the codebase's own terms
findings.html           Open findings, with the finding dots
disagreements.html      records that disagree
open-questions.html     decisions needed
field-notes.html        leads
stale.html              stale knowledge
hot-spots.html          subsystems by open findings and staleness
resolved-findings.html  resolved findings
resolution-history.html resolution history
resolved-leads.html     resolved leads and questions
sessions.html           survey sessions
contradictions.html     settled conflicts
concerns.html           review coverage
diagnosticity.html      competing explanations
how-to-read.html        Reader's guide
about.html              About this survey: how far it got, and its bookkeeping
onboarding-report.html  the imported onboarding report, as written (imported stores)
entry-point.html        the imported entry-point doc, as written (imported stores)
concern-checklist.html  the imported concern checklist, as written (imported stores)
subsystems/
  b01-<slug>.html       one page per subsystem
diagnosticity/
  dm-<id>.html          one page per matrix
assets/                 site.<hash>.css and site.<hash>.js
search-index.js         the navigation filter's index
README.md               a pointer to index.html
.manifest.json          diff-aware rendering manifest
.projection-contract.json post-xref publication and read-back receipt
```

The HTML is self-contained: it makes no network requests for fonts,
stylesheets, scripts or diagram renderers. Its one stylesheet and script are
files beside the pages, from `amanuensis_materializer/site/`. It can be opened
directly from the filesystem or served by any static server. Every page and row
is reachable with scripts off; the script adds the navigation filter, the parts
list's sort buttons, selection on the maps and the remembered state of the
Overview's map.

Status, severity, evidence-quality, and survey-depth values render with plain
language labels and explanatory hints.

### Figures

Every figure is inline SVG built at publish time from the store's records, with an
account beside it that says the same in words. The read-back counts each figure's
drawn nodes and edges against the model the store gives.

- `diagrams.py`: the survey workflow and status ladders, coverage bars, the seam
  contract and the flow strip.
- `runtime_graph.py`: the runtime boundary map. Each runtime or target is one box,
  each boundary one arrow, landing on the line inside the box it reaches that names
  its mechanism. Boxes stand in columns the way the boundaries run; runtimes the
  boundaries do not connect are separate groups, stacked below the largest. An
  imported boundary is dashed.
- `survey_figures.py`: the layer map (Architecture), the map of the parts as hubs
  and bundles (Overview), the boundary matrix (Boundaries), the file squares
  (Files), the finding dots (Open findings), and the dependency matrix and
  dependency graph (Architecture).

The dependency graph is a layered layout computed at publish time: each subsystem
sits in its layer's row, an edge that passes a row gets a waypoint in it, and
barycentre sweeps reorder each row to cut crossings, keeping the order with the
fewest. Two drawings of one thing are printed together as `Views`; `site.js` shows
one at a time with a switch, and without the script both are shown.

Each Architecture section folds under its heading (`Section.remember`). It is
printed open; `site.js` keeps a reader's choice to close it, in that browser only.

The layers are drawn in the order a survey recorded with `record_layer_order`. With
none recorded, they fall back to ownership order: a layer sinks below the layers
that use what it owns, and the page says which order it used.

## Diff-aware rendering

`.manifest.json` records, per page, the source identifiers it was
rendered from and their content hashes. Sources are one of:

- `db:<logical-name>` — canonical-JSON hash of a DB query result
- `db:imports:<kind>` — canonical-JSON hash of the imported bodies a page
  printed; no source names a file in the storage directory
- `synthetic:<name>` — no stable source; always re-rendered

On each run we:

1. Compute every page's current source hashes.
2. Write only pages whose sources changed, whose content hash changed,
   or that are missing on disk.
3. Run a global cross-reference resolver over every alive page — IDs
   like `B-01`, `CC-1`, `SM-3`, `B01-1`, `DM-5` become working links,
   skipping code fences, inline code, and self-references.
4. Write each page model as HTML. Shared navigation is rebuilt from the
   complete page plan, so renamed, added, removed, or status-changed
   subsystems are reflected everywhere in the same run.
5. Retire pages whose generators no longer exist (the HTML file and its
   manifest entry are deleted, as is any `.md` page an older version wrote).
6. Read the pages back for state markers, planned-page and local-link
   coverage, fragment targets, and each record and figure against the store.

Bumping `MATERIALIZER_VERSION` in `manifest.py` invalidates every page.
`--force-full` does a full rebuild without touching the version.

## Run

```bash
python3 materialize.py --storage /path/to/project/.amanuensis
```

With optional flags:

- `--output <dir>` — output dir (default: `<storage>/docs`); a render to any
  other directory is refused unless `--allow-external-output` is given
- `--force-full` — ignore the manifest and rebuild every page
- `--clean-publish` — render and verify in isolation before promotion
- `--readback-only` — verify the existing projection without changing it
- `--recorded-publication` — the caller records the read-back in the store
  (the MCP server passes it)

A render without `--recorded-publication` ends every page's footer with a
notice that its read-back was not recorded, since the Publication integrity
figures on About this survey come from the last recorded run. The summary's `recorded` says which.

On success the last line of stdout is a JSON summary the MCP server's
`materialize_docs` tool parses.

Every normal render writes `.projection-contract.json` after global
cross-reference resolution and HTML generation, then reads the finished pages
back on independent state, coverage, and content axes. A read-back failure
makes the command fail.

For publication, use clean staging:

```bash
python3 materializer/materialize.py --storage /path/to/conspectus --clean-publish
```

This promotes the staged output only after all three axes pass. To audit an
existing projection without changing it:

```bash
python3 materializer/materialize.py --storage /path/to/conspectus --readback-only
```

The MCP `verify_materialized_docs` tool additionally records each run and its
mismatches in `memory.db`. Verification never edits durable source records to
make them agree with a derived projection.

## Called from the MCP server

`mcp-server/src/tools/materialize.ts` exposes `materialize_docs` which
shells out to this script. Set `AMANUENSIS_MATERIALIZER` to a custom
`materialize.py` path, or `AMANUENSIS_PYTHON` to a custom Python
interpreter, to override the defaults.

## Tests

```bash
python3 test-materializer.py
python3 test-readback.py
python3 test-survey-figures.py
```

`test-materializer.py` seeds a temp DB, runs the materializer five times (full
render, no-op, prose change, add subsystem, remove subsystem) and verifies the
manifest-driven behavior at each step. The read-back suite damages finding
markers, cross-links and stale markers in the HTML and requires the gate to turn
red on the appropriate axis. `test-survey-figures.py` (SF1) seeds two stores, one
with a recorded layer order, and checks each survey figure, the Overview's order
and the script's behaviours. CI runs every gate in `.github/workflows/test.yml`;
run them one at a time, since concurrent runs can give false reds.
