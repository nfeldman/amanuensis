# Reporting Style

Use this contract for HTML labels, navigation, hints, generated prose, and
design handoffs. It governs the human projection, not identifiers stored by
the target codebase.

## Keep information architecture and interface design separate

- Let information architecture determine what exists, its hierarchy, its
  routes, and which status dimensions must remain distinct.
- Let interface design determine layout, typography, color, density, and
  interaction within that structure.
- Do not let a visual direction rename records, merge status dimensions, or
  create unsupported workflow state.
- Keep the project name as the primary identity. Present Amanuensis as the
  producing system or method, never as the project's title.

## Prose

This is guidance for an author and an editor. It is not a set of rules for a
checker. It applies the intent of ISO 24495-1: the reader gets what they need,
finds it, understands it and can use it.

Pages should be quiet, so that what matters stands out. Write the least that
serves the reader. The Amanuensis vocabulary and register below are part of the
design. Plain language means plain sentences, not giving up those words.

A model writing prose falls into the patterns it was trained on. A survey run
by one model reads like that model, and the next model's survey reads like the
next. The editor's job is to notice those patterns and keep only what earns its
place. Common ones:

- a sentence that restates the heading, label or number beside it;
- advice about using the page, or a preview of what the page is about to show.
  Advice about the code, such as which file to read first, is content;
- clauses paired or tripled for rhythm, and chiasmus or "not X but Y" that adds
  nothing;
- fragments strung together with colons and semicolons where sentences would
  read better;
- adjectives and adverbs that don't change what the reader knows;
- a section kept only because the template has a slot for it, or a lead-in line
  that labels what follows ("What to know before changing it:").

Any of these can be right in a particular place, a dash included. What matters
is whether the sentence does something for the reader. Lead with the fact:
purpose before mechanism, consequence before cause. The page should read well to
someone who listens to how prose sounds and someone who wants the facts.

## Register

Write primarily for experienced software practitioners. Prefer established
terms such as project, subsystem, component, module, interface, dependency,
implementation, finding, evidence, decision, risk, test, status, source,
revision, and next step.

Use textual-critical vocabulary only when it identifies the evidence
relationship more precisely:

- **witness** — a specific source file, revision, artifact, or recorded output
  being compared;
- **variant** — a materially different implementation or recorded reading;
- **reading** — an interpretation of behavior supported by cited witnesses;
- **locus** — the exact code or artifact location under discussion;
- **collation** — systematic comparison of witnesses or revisions;
- **apparatus** — a compact presentation of variants, evidence, and provenance;
- **gloss** or **annotation** — explanatory material attached to a technical
  record;
- **provenance**, **transmission**, and **recension** — use only when tracking
  origin, transformation, or a distinct derived version.

Do not rename ordinary software concepts merely to add atmosphere. A file is
a file unless its role as a witness matters. A finding remains a finding.

Two specialized labels are explicitly part of the Amanuensis voice:

- **Decision docket** — a bounded list of unresolved decisions and the
  information needed to make them. Do not use it as a synonym for all findings.
- **Warrants** — the explicit reasoning that connects evidence to a claim or
  recommendation. Keep the underlying evidence directly reachable.

## Avoid decorative registers

- Avoid clinical labels such as `casefile`, `triage`, `diagnosis`, or
  `condition` when the object is a finding, priority, status, or decision.
  Technical uses such as race condition and precondition remain correct.
- Avoid implying personal memory or task prediction. Prefer `Continue
  reviewing` over `Resume this report` unless reader-specific state actually
  exists and is disclosed.
- Prefer `Supporting evidence` over `Evidence trail`, and `Not yet surveyed`
  over `Unseen territory`.
- Do not style the interface as paper, parchment, a field notebook, an archive,
  or a manuscript facsimile. Textual-critical precision does not require
  antiquarian visual treatment.
- A bookish display face, square geometry, restrained rules, and a green-gray
  palette may give the report character without pretending that the screen is
  a physical page. Avoid beige fields, paper textures, curled edges, ornamental
  stamps, and redundant document furniture.
- Avoid decorative metaphor in navigation. Use direct labels that remain
  meaningful when read out of context.

## Present records for reading, not storage inspection

The published pages are HTML only; no page reproduces the schema. Each page must
choose a presentation from the reader's operation, not reproduce every stored
field as an equally prominent column.

- Use a semantic table only when readers need to compare several records on
  the same attributes in both directions. Keep row and column headers explicit.
- Use a ruled record register for records dominated by prose or for rows whose
  fields have different reading priorities. Use `<article>` for independently
  addressable records and `<dl>` for compact name/value facts.
- Keep identifiers, status, evidence quality, paths, and revision provenance
  visible but subordinate to the language that explains consequence, role, or
  scope. Do not spend a peer column on a short revision hash.
- Do not split long causal prose into parallel columns merely because the
  source has two fields. Preserve a stable reading order and a comfortable text
  measure.
- A finite run of adjacent narrative paragraphs may use the full available
  single-column measure until its own reading field reaches `120ch`. At that
  intrinsic threshold, balance it into two columns; use three columns only
  when the same field reaches `190ch`. Query the prose container rather than
  the viewport so navigation, zoom, and embedding geometry participate. Keep
  source order ordinary, preserve a single-column fallback, use generous
  gutters, and never pour records, tables, code, or an unbounded page into the
  multicolumn flow.
- Do not put critical qualifications behind disclosure by default. Disclosure
  is appropriate for receipts and supporting detail after the record is usable.
- Omit genuinely absent optional facts instead of displaying empty cells or
  false-valued boilerplate.
- Choose projections by a known schema or record type. Unknown tables remain
  tables until Amanuensis has an explicit presentation contract; text-length
  heuristics are not a substitute for semantics.

Current typed projections:

- Findings are one anchored article each: a compact full-width identity header,
  consequence-led observed behavior, then **Why it matters** where the survey
  recorded it, then root cause in sequence. Do not use a metadata rail: it makes subordinate facts consume a peer reading column.
  The consequence lede and the explanatory fields share the same reading
  measure; emphasis comes from type, not an arbitrarily narrower column. Within
  each severity group, group records under the subsystem's linked human name;
  do not repeat the subsystem as a labelled fact inside every record bar. Keep
  the finding ID and resolution together, and pin the unlabelled short revision
  to the far edge of the bar. The full semantic label may remain visually hidden
  for assistive technology. When findings are grouped by severity, carry
  severity once in the plain-language group heading rather than repeating it in every article. Do
  not append a bare parenthesized count to that heading; expose counts where a
  reader is actually comparing quantities. Treat severity as one ordinal ramp:
  low is neutral, then consequence increases through amber and vermilion to
  crimson. Keep enough chroma that the middle of the ramp does not collapse
  into several indistinguishable browns.
  The written label remains authoritative; color is a redundant signal. Render
  the severity group as one heading with a small color mark, never as a compact
  status tag attached to a separate display word.
- File ledgers are lists of groups: the shared `Why in scope` account leads each
  group with its classification, count and revision, and every path is its own
  nested item, anchored once. A row with a reason of its own is a group of one.
- The calibrated concern checklist is a grouped reading register. Carry
  category and territory once in a plain-language family heading, then give
  each concern a compact identity bar containing its code and primary
  subsystem routes above a full-width probe. Do not repeat category,
  territory, or `What to examine` as row labels. Omit bare parenthesized totals
  from the HTML heading; the store and its tools hold every field in full.
  Suppress a concern-code tooltip when its defining probe is the
  adjacent record body, but retain subsystem definitions when only their
  compact coordinates are present.
- Concern-review records keep concern, verdict, evidence, and any actual
  linchpin together; rationale receives the reading measure.
- Symbol/role/source inventories and subsystem plans are record registers.
- State-container lifecycles and other genuine cross-record comparisons remain
  tables. A large sparse coverage matrix is different: make a sparse index of
  recorded reviews the default HTML surface, separate neutral coverage measure
  from review outcome, and omit unassessed intersections from that overview.
  Its explanatory prose uses the report's ordinary `120ch` reading measure;
  do not restore a narrower local column around the coverage apparatus.
  Retain the complete semantic matrix as secondary apparatus for exact
  row-and-column lookup, with sticky headers and a bounded local scroll area.
  This is progressive disclosure of comparison detail, not deletion of data.
  Merge a subordinate location into the row header when that improves scanning
  without losing its label.
- Two-column term/meaning and metric/value data become definition lists.

Use ruled registers rather than a grid of rounded cards. The goal is a quiet,
continuous reading surface with clear record boundaries, not a dashboard tile
for every row.

Color must follow the enum it encodes. Survey depth and evidence quality use
sequential green-gray ramps; severity uses an ordinal warm ramp; concern
disposition and finding resolution use their own categorical mappings; source
alignment is a separate binary relationship. Do not use omnibus `good`, `bad`,
or `warning` colors across these axes. Compact tags may tint their background
from the same axis color, but section headings must not masquerade as tags.
Never make `low`, `ruled out`, or `source aligned` look like the same claim as
`mapped`.

Keep the green system rooted in foliage rather than blue-green institutional
teal: quiet olive neutrals for large or low-information marks, darker leaf
greens for light-theme links and completed states, and sunlit yellow-green only
for small high-information accents in dark mode. Preserve neutral large-area
surfaces so the chromatic marks keep their information value.

## Architecture and source routes

- Treat an opaque known identifier as a coordinate plus a definition, never as
  self-explanatory copy. When its definition is not already visible beside it,
  wrap the token in semantic definition markup with a descriptive native title
  and matching accessible name; this is especially important in table headers,
  matrix axes, and compact cross-references. When the human name or expansion
  is immediately adjacent, leave the code as ordinary text: a repeated tooltip
  and dotted affordance add noise without restoring any missing context.
- Keep compact status and evidence labels intact. Reflow the whole fact or fact
  group at a narrower measure; never break a status badge inside a word merely
  to preserve a metadata column.
- Do not present a nodes-only diagram as a dependency graph. If no dependency
  edges are recorded, say so and render the linked subsystem inventory as a
  layer atlas. Never infer edges from names, prefixes, or nearby seams.
- A topology view must retain a complete readable relation account. Group seams
  into connected areas, name the hub where one exists, keep the shared object
  out of a cramped edge label, and link every subsystem and seam.
- Project a typed runtime-boundary table as an embedded SVG generated during
  materialization, with the complete readable relationship account beside it.
  Preserve each recorded source, mechanism, and target verbatim; do not merge
  apparent aliases or infer missing edges. The published page must not require
  Mermaid or another diagram runtime in the browser.
- Use a compact atlas for place and a separate topology for recorded relations;
  neither should become a decorative heroic graph or the only route to content.
- Draw the layers in the order the survey recorded (see `records.md` § Layer
  order); without one, say which order the page fell back to. A map of the parts keeps
  a complete readable account beside it (each subsystem, its layer, and the
  boundaries it shares), and every tile links to its subsystem.
- When the recorded workspace's origin is on `github.com`, `gitlab.com` or
  `bitbucket.org`, make file identities, and repository paths that prose names,
  open the path on a branch the origin is known to have: the default branch,
  or a pushed branch holding the checked revision when the default branch does
  not. Never link a commit, which breaks until it is pushed. Link only paths
  the file ledger holds and the linked branch has, as of the last fetch; a file
  added since the last push is marked and not linked. Keep the full
  repository-relative path visible and copyable. Never guess a repository URL:
  a self-hosted forge gets no links.
- Every such path, linked or not, carries `data-source-path` (repository-
  relative) and `data-source-rev` when the revision is known. These attributes
  are the contract other readers, such as an editor showing the pages, resolve
  paths by; keep them on any new path printing.
- Translate method/storage labels at the projection boundary. Prefer `Concern
  review` over `Concern dispositions`, `Start here` over `Jump-in reading`, and
  `Related subsystems` over `Cross-references` as page headings. Durable schema
  names may remain unchanged.

## Projection copy examples

| Avoid | Prefer |
|---|---|
| Casefiles | Findings |
| Four conditions | Project status |
| Resume this report | Continue reviewing |
| Evidence trail | Supporting evidence |
| Unseen territory | Not yet surveyed |
| Living architecture evidence register | Architecture survey produced by Amanuensis |

Keep labels concise. Put qualifications in adjacent hints or definitions,
not in invented terminology.
