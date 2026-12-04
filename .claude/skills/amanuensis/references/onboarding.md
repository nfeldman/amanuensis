# Onboarding (8 phases)

Run this when the project's `db_exists` is false or the user explicitly says
"run onboarding". Unlike per-subsystem surveys, **the coordinator executes
onboarding directly** — there is no per-phase agent for this pass. The
phase agents (scoper, structural, concerns, adversarial) are for
per-subsystem surveys, not the first-pass repo walk.

The eight phases below run **continuously** under autopilot. You do not pause
between phases. Anything you can't decide cleanly gets logged via
`record_open_question(category, question, what_assumed, ...)` and you keep
moving. The full open-question queue is surfaced at the end of Phase 7 for
the human to work through asynchronously. See `open-questions.md` for the
categories.

## Setup

1. Call `start_session(intent="onboarding")`. Remember the `session_id`.
2. Capture the canonical-branch HEAD SHA: `git rev-parse HEAD`. This is
   the onboarding SHA — every `ref_sha` for evidence collected in this
   pass uses it.

## Phase 0 · Orientation

- Confirm you can read the workspace; list top-level contents.
- Exclude `.amanuensis/` from every repository scan and file ledger. It is
  Amanuensis's project-local state, not evidence about the target system.
- Read `references/concern-territories.md` (the territory catalog used
  in Phase 4) and `references/records.md` (which record holds what).
- Enumerate available language-intelligence tools (call hierarchy, find
  references, go-to-definition). Note results — they shape all later
  navigation. If only grep is available, say so: it changes how Phase 2
  reads.

## Phase 0b · What the survey leaves out

The survey set is the tree at a revision minus three kinds of path: those the
repository's own ignore files match, those the owner excluded, and those
onboarding sorted as meta. Three tools record and read it.

- `set_scope_rule(pattern, action, reason, owner_words)` records an owner
  rule, `exclude` or `include`. Call it only when the owner has asked. A rule
  without `owner_words` is refused: quote the owner's own words that asked for
  it, and record no rule the owner did not ask for.
- `record_scope_sorting(pattern, category, description, inventory)` sorts a
  path or prefix as `product` or `meta`. A meta row needs an inventory: each
  citation names a file under the row's pattern, and the server refuses one
  which is outside the pattern. Each citation needs both a line_range and an
  excerpt, checked against the file at the last reconciled revision as
  `add_evidence` checks a citation. The inventory is accepted even when the
  path is already excluded, and it never becomes evidence.
- Both writers refuse a pattern that is not one a scope row can hold: one
  with `..`, a leading `/`, or `.amanuensis/`.
- A row is withdrawn by a later row that names it in `supersedes`. A
  `supersedes` that names no row is refused, since get_scope lists the active
  rows and their ids, and so is one naming a row that is already withdrawn by
  a later one.
- `get_scope(path)` names the owner rule, sorting row or gitignore match that
  decides a path, and lists the unsorted paths.
- Neither writer reconciles. Run `detect_changes` after recording rows.

Run Phase 0b in this order. It comes before Phase 1, so every later phase works on
the survey set.

1. Call `set_git_state(canonical_branch, onboarding_sha=HEAD,
   last_checked_sha=HEAD, branch_convention, detected_branches)`. It moved here
   from Phase 7, because `detect_changes` refuses without it: *"git_state not
   initialized; call set_git_state first"*.
2. Record any owner rule the request states with `set_scope_rule`, quoting the
   owner's words in `owner_words`. If the request states none, record none.
3. Run `detect_changes(current_sha=<HEAD>)` to see the gitignore matches, the
   owner's exclusions and the paths still unsorted.
4. Sort every path not yet excluded, by directory prefix where a prefix is
   uniform and by single path where it isn't. Every path no row covers counts
   as unsorted, and the code is sorted too: the code's prefix, such as `src/`,
   gets a `product` row like any other.
   - Product is code, or material relevant to code: tests, fixtures, build, CI,
     configuration, and documentation that ships or describes use.
   - Meta is material about the project rather than part of it: plans, specs and
     reviews of past work, research, recorded evidence, and notes.
5. For each meta prefix, list its files and open the first lines of a sample:
   every file up to 5, otherwise 5 spread across the listing. Cite each one
   with its line range and an excerpt.
6. Record the sorting with `record_scope_sorting`: a `product` row for each
   product prefix, and a `meta` row for each meta prefix with the citations from
   step 5 as its `inventory`.
7. Run `detect_changes` again and confirm `unsorted` is 0. If paths remain,
   sort them and run it once more.

When in doubt, sort as product, because a wrong product costs reading time while
a wrong meta hides code. Log the doubt with `record_open_question`.

## Phase 1 · Repository shape

Explore top-level. Identify languages, build systems, code generation,
module structure, version control. Produce the **directory cluster
table** (one row per significant directory: apparent role, language,
confidence, notes). Continue to Phase 2.

## Phase 2 · Runtime boundary map

Processes, services, IPC mechanisms, external dependencies. Produce the
**runtime boundary table** (one row per process / service: language,
peers, mechanism). Each crossing between two runtimes is one row: the
runtime it leaves and that runtime's language, the runtime it enters, the
mechanism, and a note where a reader needs one. Add an `add_evidence` row for
each crossing as you read it (a `symbol` must name a definition; a free-text
label belongs in `note`), and carry the ids to Phase 7, which records the
rows with `record_runtime_boundary`. The architecture page is built from
those records and from nothing else; with none recorded it says no map is
recorded and `materialize_docs` lists the slot in `unfilled_slots`. Continue
to Phase 3.

## Phase 3 · Stateful entity identification

Caches, locks, persistent state, cross-request state, concurrency
primitives. Produce the **stateful-entity table** (name, location, what
it stores, lifetime, populated by, invalidated by). Continue to Phase 4.

## Phase 4 · Concern calibration

This is the territory pass. For each territory in
`references/concern-territories.md`:

- **Applicability check.** Does it apply to this codebase's languages,
  runtimes, and concurrency model?
- **If yes**: derive 1–4 codebase-specific concern entries via
  `add_concern(code, category, origin="seeded", notes, territory, probe)`.
  Codes should be short ids (e.g. `CC-1`, `RC-2`) so they survive in
  dispositions later. `territory` is the territory's id (`T7`) and `probe`
  the check that tests the concern here; `add_concern refuses: territory is
  the id of a territory in concern-territories.md` when it is named in words.
- **If no**: keep the condition that rules the territory out, for
  `record_territory_disposition` in Phase 7. Do **not** silently skip.

A well-formed concern is codebase-specific, falsifiable by static
analysis, non-redundant, and scaled to defect surface area. A malformed
concern is generic ("does this codebase have caching bugs?") or
requires runtime to falsify.

The checklist drives every subsystem's Phase 3, so calibration quality
matters. If a territory's applicability is genuinely uncertain — the
codebase has hybrid semantics, or you can't tell whether a substrate is
in use without runtime evidence — record an
`record_open_question(category="ambiguous-evidence")` and proceed with your
best read. Continue to Phase 5.

## Phase 5 · Draft master plan

Enumerate subsystems. For each, call
`upsert_subsystem(id, name, status="unmapped", layer, scope,
jump_in_reading, notes, priority)`.

`status` is the first rung of the ladder every later phase climbs, and a
status is a claim about work that happened. The server refuses an advance
the record does not support. Each refusal below is quoted in the words it
comes back in.

- To `structural`, the scoping phase must have populated the ledger:
  *"the file ledger is empty"*.
- To `structural`, the structural pass must have recorded a claim:
  *"no current claim carries a claim_key beginning"* the subsystem's id.
- To `structural`, the subsystem's domain vocabulary must be discharged or
  declined. A pass that *"neither defined a domain term for this subsystem
  nor declared that it has none"* is refused. One term with a `first_seen`
  anchor that resolves is enough, and so is `decline_domain_vocabulary`
  with the reason none applies; there is no quota, and "none" is a real and
  common answer that has to be said out loud.
- To `concerns`, the structural phase must have answered for its prose:
  *"no structure narrative has been recorded or declined"* is refused.
  `record_narrative(section="structure")` records it, and
  `decline_narrative` says there is none to write.
- To `adversarial`, the concern pass must have written dispositions:
  *"no concern dispositions have been recorded"*.
- To `concerns`, `adversarial` or `mapped`, every disposition must rest on
  an attached evidence row whose revision resolves. One *"answered from
  nothing"* refuses the advance, and so does one whose evidence sits at a
  commit the workspace can no longer reach — *"an unreachable anchor cannot
  be verified in place"*.
- To `mapped`, every current claim must carry a challenge outcome,
  recorded with `record_claim_challenge`:
  *"current claim(s) carry no challenge outcome"*.
- To `mapped`, every scoped file that carries the survey obligation must have
  been read: *"still 'candidate', never examined"* names the files left at
  `candidate`. Record each with `update_file_classification` as `examined`,
  or as `deferred-with-reason` with the reason it was left unread.
- To `mapped`, the store must be reconciled against the tree. *"the store
  has not been reconciled against the repository at"* the revision being
  claimed is the sentence; run `detect_changes(current_sha=<HEAD>)` and
  assign or exempt every unledgered path it reports.
- To `mapped`, the purpose and the account must each be recorded or declined:
  *"no purpose is recorded or declined"*, and *"no account is recorded or
  declined"*. `references/explanations.md` describes both ways to answer.

Two more bind outside the ladder. Every durable write *"requires an active
session. Call start_session first."* — Phase 0 opened one. And a store that
discarded a prior conspectus is not fully surveyed while *"carried
finding(s) have no terminal outcome"*: each inherited defect is re-found as
a successor finding, ruled out with evidence collected in this store, or
marked repaired at a commit that resolves.

**Rank every subsystem by survey priority** (1 = survey first). Base
the ranking on signal strength:

- High defect surface area (concurrency, caches, seams) → higher
  priority.
- Subsystems other systems depend on structurally → higher.
- Subsystems where the concern checklist points to unresolved risk →
  higher.
- Pure ornamentation, demonstrably-trivial wrappers → lower.

Ties are fine. Use dense ranks (1, 2, 2, 3) rather than sparse
(1, 3, 3, 5) unless spacing carries information. Two subsystems at
priority 2 means "both equally important next after #1."

Order the subsystems by layer, then by priority within each layer; the
`survey-plan` narrative in Phase 7 records that order. If two subsystems are genuinely tied and the
tiebreaker matters,
`record_open_question(category="priority-ranking")` and proceed with
the tiebreaker you picked.

**Order the layers for the pages.** The published map draws one row per
layer, and the order of the rows is yours to judge. Weigh the orderings this
codebase could take, pick one, and record it with `record_layer_order`,
with a short tile label for each subsystem whose name is long. An order
that leaves a layer out is refused:
*"layers names every layer the subsystems record, once each, top first"*.
`references/explanations.md`
§ `record_layer_order` lists the orderings to weigh and every refusal. Without one the pages fall back to an order computed
from the seams and say so. Continue to Phase 6.

## Phase 6 · Questions for the human (logged, not blocking)

Under autopilot this phase **does not gate**. The three tiers below
become `open_question` rows the human resolves asynchronously:

- **Tier 1 — Blockers.** Without an answer, certain subsystem areas
  cannot be reliably mapped (e.g. "what are the tenancy semantics
  here?"). Log as `category="domain-knowledge"` or `"scope-judgment"`.
  Always populate `what_assumed` — your best read becomes the working
  assumption until the human contradicts it.
- **Tier 2 — Priority shapers.** Answers would re-rank subsystems by
  risk. Log as `category="priority-ranking"`.
- **Tier 3 — Context.** Answers would reduce false positives on
  surprising patterns. Log as `category="ambiguous-evidence"` or
  `"other"`.

Proceed to Phase 7 with the working assumptions in place. The human
will see the queue at the Phase 7 checkpoint.

## Phase 7 · Produce the conspectus

- Record what Phases 1–6 found. Nothing is written to the storage directory:
  the subsystem, finding, field-note and concern tables already hold the master
  plan, the findings index and the field notes, and the records below hold the
  rest. Every record that cites a reading takes `evidence_ids`, the
  `add_evidence` rows the text was written from, and the onboarding SHA as
  `ref_sha`. A body is prose and lists with no heading or table line; the page
  owns its structure. `references/records.md` says what each record holds.
  - The project's name:
    `record_project_profile(name, ref_sha=onboarding_sha)`.
  - The purpose, in one paragraph that says what the system does:
    `record_explanation(subject_type="project", slot="purpose", body,
    evidence_ids, ref_sha=onboarding_sha)`. No status vocabulary and no count.
    The overview takes its thesis from this record and from nothing else.
  - Each row of the runtime boundary table from Phase 2:
    `record_runtime_boundary(from_runtime, from_language, to_runtime,
    mechanism, notes, evidence_ids, ref_sha=onboarding_sha)`.
  - The project narratives, one call each. `repository-shape` holds the
    directory clusters from Phase 1; `runtime` what runs and how the parts call
    each other, from the Phase 2 evidence the runtime boundaries cite;
    `stateful-entities` the Phase 3 entities;
    `concern-calibration` how the checklist was calibrated; `start-here` what to
    read first, for a bug report and for a feature request; and `survey-plan`
    the order of the survey, which needs no evidence. Put a part of a section
    under its own `topic`:

    ```
    record_narrative(subject_type="project", section="repository-shape",
      body, evidence_ids, ref_sha=onboarding_sha)
    record_narrative(subject_type="project", section="runtime",
      body, evidence_ids, ref_sha=onboarding_sha)
    record_narrative(subject_type="project", section="stateful-entities",
      body, evidence_ids, ref_sha=onboarding_sha)
    record_narrative(subject_type="project", section="concern-calibration",
      body, evidence_ids, ref_sha=onboarding_sha)
    record_narrative(subject_type="project", section="start-here",
      body, evidence_ids, ref_sha=onboarding_sha)
    record_narrative(subject_type="project", section="survey-plan",
      body, ref_sha=onboarding_sha)
    ```
  - The calibrated checklist, from Phase 4: `add_concern(code,
    origin="seeded", category, territory, probe)` for any concern not yet
    added, and for each territory of `references/concern-territories.md`,
    applying or not, `record_territory_disposition(territory,
    disposition, condition, ref_sha=onboarding_sha)`. A disqualified territory
    names the condition that rules it out.
  - Observations that are not yet findings: `add_field_note`.
- A writer refuses in its own words and names the repair, for example
  *"record_runtime_boundary refuses: a crossing cites the evidence it was
  written from"*, *"record_project_profile refuses: a name is one line of at
  most 120 characters"* and *"record_territory_disposition refuses: a
  disqualified territory names the condition that rules it out"*.
- Check the purpose and the narratives against what a new reader needs. Read
  them back with `get_explanations(subject_type="project")` and
  `get_narratives(subject_type="project")`: a new LLM reading only those must
  answer "what does this system do? what do I map first? given a bug report,
  what do I read first? given a feature request, what mode applies?" If one
  cannot be answered, record a new row; the newest row for a section and topic
  is the one served.
- Call `materialize_docs()` to render the navigable human docs. It returns an
  `html_entrypoint`; this self-contained HTML index is the human surface,
  and no Markdown page is written beside it. It also
  returns `unfilled_slots`: one row for each slot that nobody has recorded,
  with the tool call that fills it. The slots are `thesis`,
  `runtime-boundary-map` and `subsystem-vocabulary` and, once a subsystem
  reaches `structural`, `subsystem-purpose`, `subsystem-account` and
  `project-account`. Fill the rows you can and report the others in the
  Phase 7 checkpoint summary; the render is published either way.
- Call `end_session(outcome="completed")`.

The purpose answers what the system does in a paragraph. The longer explanation
is the **project account**, which
`references/explanations.md` describes. No subsystem has been read yet, so it
is not written here: `record_explanation` refuses until one has, saying *"no
subsystem has been read to 'structural'"*. The project account is recorded once
the first subsystem reaches `structural`, with `record_explanation(
subject_type="project", slot="account", body, evidence_ids, ref_sha)`, or
declined with `decline_explanation` and the reason. It is revised at each later
packaging.

A subsystem owes its own purpose and account before it reaches `mapped`. The
advance refuses, through `update_subsystem_status` and `upsert_subsystem` alike,
when either is neither recorded nor declined: *"Either record_explanation with
the evidence it was written from, or decline_explanation with the reason none is
written"*.

Commit at every phase boundary. Storage is a git repo;
`commit_phase_gate(label="Onboarding Phase N · <name>")` covers it.

## Phase 7 checkpoint summary

Once `materialize_docs()` returns, emit a one-screen summary:

- Subsystem count by layer, top-ranked priorities.
- Concerns derived (count by territory applicability vs. disqualified).
- Open-question queue (count by category, with a one-line preview of
  the highest-impact entries).
- Each `unfilled_slots` row that is still open, with its `discharge`.
- Exact `html_entrypoint`. Do not make a person infer the HTML entry page from
  the output directory.

Then continue to the next work implied by the request. For an unscoped cold
start, survey the highest-priority `unmapped` subsystem and proceed through the
remaining plan. For a named subsystem, survey that subsystem. There is no
review gate between onboarding and survey work.
