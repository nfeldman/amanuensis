# amanuensis-memory

MCP server that owns the persistent storage for the Amanuensis agent toolkit.
It replaces fragile `sqlite3`-in-bash patterns with typed tools over a SQLite
database (WAL mode, via `better-sqlite3`).

## What it does

- Resolves collision-resistant shared-storage identity from the Git host and
  full repository namespace (or a hashed canonical workspace path as fallback)
- Creates `<project>/.amanuensis/memory.db` on first use and migrates the prior
  home-directory convention only when project identity can be verified;
  unverified or divergent state is preserved and reported rather than guessed
  together
- Initializes `.amanuensis/` as an independent git repo and locally excludes it
  from the surveyed repo so phase gates never stage or commit source changes
- Rejects storage symlinks and incompatible shared-store identity before writes
- Exposes a typed tool surface over the conspectus schema, plus a
  `materialize_docs` tool that shells out to the Python materializer

The legacy subsystem status is a coarse workflow marker. `adversarial` permits
that pass and `mapped` marks workflow completion, but neither value alone proves
that every finding survived challenge; use recorded adversarial evidence or a
terminal independent-review aggregation for that claim. Current concern
dispositions are mutable summaries, while temporal claims, finding-resolution
events, decisions, and storage Git provide the versioned history surfaces.

## Unattended refresh protocol

The refresh tools compose change impact, revalidation, and projection proof
without treating a worker callback as completion:

1. `plan_refresh_run` writes an immutable commit/provider/budget/authority
   manifest. A configured provider inside this envelope is preauthorized;
   provider expansion, output outside project storage, and irreversible side
   effects are blocked before dispatch.
2. `execute_refresh_run` advances durable stages and creates provider-outbox
   attempts. A worker adapter reads the attempt's `runtime_route` and
   `runtime_input` from `get_refresh_run`.
3. The adapter returns through `land_refresh_result` or
   `fail_refresh_result`. Accepted work is closed through
   `score_refresh_result`, which retains A3's evidence and boundary gates.
4. `resume_refresh_run` adopts deterministic children after interruption and
   advances only from database state. A run becomes complete after exact
   revalidation fan-in and state/coverage/content read-back of the clean
   projection. `cancel_refresh_run` preserves prior attempt history.

`simulation_crash_after` exists only for fault-injection tests. The provider
outbox is deliberate: external API calls cannot share a SQLite transaction,
so dispatch and landing are separate, auditable boundaries.

## Independent review protocol

The review-analysis tools turn a published ReviewBrief into staged,
observe-only work packets. Generators land candidates before hypotheses are
frozen. Refuters then receive anonymous claims and evidence without generator
rationale or identity. Verifiers receive the same claims plus pooled evidence,
but no refuter verdict or rationale. Only after every planned pass lands can a
mechanical aggregation retain, contest, or defeat a hypothesis; defeat requires
new evidence found by a refuter and independently reused by an overturning
verifier.

Blind evaluation uses sealed clean, marker-only, treated, and null arms with at
least two replicates per condition. Scoring checks the shapes of the packets
actually dispatched, preserves matched-arm denominators, reports test-retest
Jaccard and metric step size per cell, never pools conditions, and excludes any
run whose structural or content canary fires. The deterministic harness proves
protocol custody and red-gate behavior; it does not establish the semantic
quality of a model, the benefit of additional compute, or an effect size for
model heterogeneity.

## Composition and integral HEAD protocol

Composition runs list every expected artifact, commit, test, and A7 review
result before collection. Each item names whether its verification object is a
unit or the assembled repository. A landed worker message is only an
observation: a separate scorer checks it against the artifact registry, Git,
test identity and exit status, or a terminal review aggregation. Fan-in reports
the realized expected/dispatched/landed/scored/passed/failed/deferred N and
cannot turn green from a nonempty subset.

After all unit items pass, one integral lane receives the exact assembled HEAD
and tree, every impacted seam with named concern codes, and the remaining
composition-scoped checks. It must report a clean worktree at that same commit.
Deferred concerns are blocking rows with an open obligation destination and
remain visible in reconciliation. The A8 corpus deliberately changes a
producer version while both producer and consumer unit checks still pass; only
the integral contract fails. A follow-up compatibility commit demonstrates the
same instrument reaching green.

The live tool inventory below is auto-generated from the running server's
`tools/list` response — do not hand-edit. Run `node scripts/gen-tool-inventory.mjs`
to regenerate; CI fails if the block is stale.

## Review session and export protocol

A review session derives an immutable, compact decision surface from a terminal
composition reconciliation. Operational rules keep a reopened verified repair
as a regression, an open finding anchored before the change base as a latent
defect, a disproved finding as ruled-out history, an open candidate concern as
an unverified suspicion, and an open question as an unknown. These labels are
data, not presentation prose.

Each compact item has a stable content-derived ID, a durable record URI, and a
single expansion call that returns its source record, cited evidence, and
backlink. Actionable claims without evidence are rejected, except for an open
obligation whose structured row is itself the work-custody record. Completion
stores advice furnished separately from decisions accepted.

Exports are fixed beneath project storage and emitted as canonical JSON plus a
Markdown view. Before an export can count as verified, a separate read-back
reconciles session identity/state, exact item coverage, and item content hashes.
Lexical containment and real paths of existing ancestors reject symlink-parent
escapes. Evaluation captures verification minutes and missed-constraint counts;
satisfaction is optional context rather than the success measure.

## CodebaseBrief contract

`CodebaseBrief 1.0.0` is the stable seam between Amanuensis records and review,
design, or generative sessions. It is deliberately not a serialization of
SQLite tables. `prepare_codebase_brief_source` freezes one task-bounded source
manifest from an A9 review session, direct task constraints, and any
provenance-bound inferred intent or candidate options. All projections retain
that source hash and copy selected candidates without changing their truth.

Every candidate carries a stable ID and hash, an explicit epistemic kind,
record URI, provenance, validity, declared modes, and relevance terms. The
contract keeps observed behavior, direct intent, inferred intent,
recommendations, inferences, and open questions distinct after JSON round-trip.
The JSON Schema ships in `contracts/codebase-brief.schema.json`; the runtime
semantic validator additionally reconciles hashes and the exact source census.

Selection is `registry-then-lexical-v1`: explicit IDs resolve locally before a
deterministic lexical rank, and the trace records `model_calls: 0`. A caller may
explicitly request a candidate outside a mode's normal policy, but that override
is visible as `registry-exact`. Every remaining candidate appears once in the
omission ledger with a `policy`, `irrelevant`, or `budget` reason. Missing
epistemic metadata, category drift, hash drift, duplicate accounting, and silent
truncation are invalid.

## Dialectical design sessions

Design sessions bind three immutable CodebaseBrief projections to independent
immanent, adversarial, and speculative lanes. Each has its own controlled
section set, context profile, provider/model identity, and mandate. All packets
dispatch before any output can land, and none contains another lane's output.
Each option explicitly records what it preserves, rejects, enables, and
forecloses, along with cost, reversibility, evidence, gaps, falsifiers, and
research needs.

Mechanical aggregation runs only after exact three-lens fan-in. It keeps
preference and option-field disagreements, and furnishes an advice-only lean
only when an option has an independent strict majority, decisive evidence, and
no unresolved mutually exclusive or highest-priority desire. Otherwise the
result is underdetermined and names the missing human desire. Blind evaluation
packets anonymize lanes, remove runtime identities and condition labels, and
halt when supplied content canaries survive.

## Decision custody

Decision records separate proposal authorship from acceptance authority. A
model, human, or owning system may draft an immutable revision, but only a
human or owning-system event whose scope matches the decision may authorize the
`draft → accepted` transition. SQLite requires that event before both the
status transition and the current-authority pointer. Rejection, supersession,
and invalidation retain the original payload and append events; reconsideration
always creates a successor revision.

Each revision carries direct desire sources, the selected option, rejected
alternatives, constraints, consequences, falsifiers, typed premises, and code
links. `detect_decision_impacts` compares applied A2 impacts with accepted
premises and creates a blocking decision-review obligation without changing
the accepted row. `CodebaseDecision 1.0.0` projections are source-authoritative
copies for Chorusmith custody; three-axis read-back rejects missing authority,
alternatives, desire sources, or falsifiers.

## Research-question broker

`ResearchRequest 1.0.0` is the decision-bound seam from Amanuensis to
Scholiast. Admission requires a real decision revision and field, current local
evidence, an exhausted repository search, named source classes and
disconfirmers, a bounded budget, and transparent expected-information-value
inputs. Curiosity-only proposals are retained as rejected; incomplete or
low-value proposals are retained as nonblocking deferrals. Exact duplicates
link their prior request unless an existing changed premise is named.

Only admitted requests can dispatch. The handoff records an existing durable
`scholiast/<slug>` workspace, required output, established and ruled-out ground,
held evidence, source-quality guidance, access-status degradation, budget, and
decision destination. Landing re-reads and hashes its artifacts. Source rows
retain locators, class, access status, excerpt, and limitation.

External testimony is stored separately from repository-backed temporal claims.
It may target a hypothesis, option, premise, or confidence reason, but never a
code observation, and its target must match the admitted request. A conflict
with current code behavior creates an open typed contradiction and preserves
both records. Consumption names the exact changed
field or why nothing changed; it cannot mutate accepted decision history.

## The survey set

A survey accounts for the **survey set**, not for every path in the repository. The
survey set is the tree at a revision minus three kinds of excluded path: those the
repository's own ignore files match at that revision (`gitignore`), those the owner
excluded (`user`) and those onboarding sorted as `meta`. Every reader that used the
whole tree as its denominator uses the survey set instead: reconciliation, the ledger,
the `mapped` and publication checks, the pages, read-back and the completion checker.
`src/scope.ts` holds the matcher and the resolution; `src/invariants.ts` holds the
standing checks.

**Precedence.** A pattern is an exact path, a directory prefix ending in `/` or a glob.
When more than one rule matches a path:

1. The owner's rules win over everything. An include returns the path to the survey
   set, and between two owner rules the more specific pattern decides, the later rule
   winning a tie.
2. Then gitignore: a path the ignore files match is excluded.
3. Then sorting: the most specific sorting row decides, `meta` excludes and `product`
   keeps the path in. In `sorted` mode a path no sorting row covers is unsorted. It stays
   in the survey set and is still owed a ledger row.

**Records.** `set_scope_rule`, `record_scope_sorting` and `get_scope` write and read
five append-only tables: `scope_rules`, `scope_sorting`, `scope_inventory`,
`scope_exclusions` and `scope_mode_changes`. A rule is withdrawn by a later row that
names it in `supersedes`, never edited. A `meta` sorting row carries an inventory of
cited files, kept in `scope_inventory` apart from evidence so that no page prints it.
`detect_changes` writes the resolved exclusions in the same transaction as its
`scope_reconciliations` row, which gains the columns `scope_digest`, `exclusion_digest`,
`excluded`, `unsorted`, `survey_paths` and `scope_mode`. A reader that re-checks a
reconciliation recomputes both witness digests, `scope_digest` over the active rules and
sorting rows and `exclusion_digest` over that reconciliation's exclusions, with the
formulas restated rather than imported (`scopeDigest` and `exclusionDigest`). Recording
a rule therefore takes the standing away until `detect_changes` runs again.

**Gitignore at a revision.** The ignore files are read from the commit, not from the
working tree. `resolveScopeAtRevision` writes them into a scratch repository and runs
`git check-ignore --no-index` over the tree's paths, so the answer is git's own and a
property of the revision. The result is cached under the ignore files' blob ids and the
tree's path set; a git failure fails the reconciliation and names the command.

**Modes.** A store is in `sorted` mode or in `legacy` mode, by its latest
`scope_mode_changes` row. A store that already had ledger or reconciliation rows when
this version first opened it is `legacy`, and moves to `sorted` when its first sorting
row is recorded. In `sorted` mode, publication through `requireCompleteReconciliation`
is refused while any survey path is unsorted, and the refusal names up to 20 unsorted
paths. The `mapped` advance keeps its rule: a reconciled store is enough.

**Writes and reads.** `requireSurveyScopeForWrite` refuses a new record that names, or
rests on the evidence of, an excluded path, and says how to bring the path back: an owner
include rule. Reads are never refused. `describe_locus` answers an excluded path as
`excluded` with its source and rule, and the code index filters excluded paths at query
time unless `include_excluded` is true, because the index is a cache keyed by content.
A ledger row that predates an exclusion is kept but inactive, reported as
`excluded_with_rows`, and owes no work. An older record's citation of an excluded path
prints as plain text, with no link and no index entry.

**Pages.** The pages omit every path the scope leaves out. The overview carries one
line with a count for each source and the owner's rules by pattern, and never lists the
paths. A ledger-exempt classification inside the survey set, such as `generated-ignore`,
keeps its behaviour and still prints.

**Migration.** The new tables come from `schema.sql` on every open. The six
reconciliation columns come from one numbered migration step, and the first
`scope_mode_changes` row is seeded after the schema runs. A legacy store changes in one
way: paths its ignore files match leave the survey set.

**Gates.** Each packet of `design/scope/PLAN.md` has one gate, and CI runs each of them:

- `dev/test-scope-backlog.mjs`
- `mcp-server/test-scope-schema.mjs`
- `mcp-server/test-scope-resolve.mjs`
- `mcp-server/test-scope-tools.mjs`
- `mcp-server/test-scope-reconcile.mjs`
- `mcp-server/test-scope-consumers.mjs`
- `mcp-server/test-scope-write-guard.mjs`
- `mcp-server/test-scope-attach-guard.mjs`
- `dev/test-store-fully-surveyed-scope.mjs`
- `mcp-server/test-scope-standing.mjs`
- `materializer/test-scope-pages.py`
- `dev/test-skill-scope.mjs`

<!-- TOOL-INVENTORY-START -->

_235 tools across 50 groups. Generated from `tools/list` — do not hand-edit._

### `artifacts` (3)

| Tool | Description |
|---|---|
| `register_artifact` | Record that a file the server wrote exists and capture its content hash. Only kind 'other' (the server's own exports) is accepted; every hand-written kind (onboarding-report, entry-point, master-plan, findings-index, concern-checklist, field-notes, subsystem-survey, seam-assessment, dispatch-prompt) is refused with the record tool that replaces it, because that prose is recorded in the store. `path` is relative to the project storage directory. If the file exists, its size and sha256 are computed automatically. |
| `list_artifacts` | List registered files: the server's own exports (kind 'other') and any row an earlier version registered. Filter by kind and/or subsystem_id. |
| `rehash_artifact` | Re-read a registered file from disk and update its stored content_hash + bytes. Only kind 'other' (the server's own exports) can be rehashed; a row of a hand-written kind is refused with the record tool that replaces it. |

### `carried` (7)

| Tool | Description |
|---|---|
| `begin_carry_run` | Open the record of one carry: which archive is being carried from, why, how many findings it declares (expected_count), and how many this run commits to writing (imported_count). Every reinitialization writes one, including a reasoned empty one with source_kind 'none' and both counts zero — without it 'nothing was carried' and 'nobody ran a carry' are the same reading. The row is append-only; carry_finding refuses past imported_count and finish_carry_run refuses while the counts and the rows disagree. |
| `carry_finding` | Carry one finding out of an archived conspectus into this store, as an obligation to decide rather than a finding this store confirmed. Every archived finding is carried whatever its archived resolution state; one the archive had already closed is recorded with the outcome 'archived-terminal' by this call, which is the only writer of that outcome. A carried record is unique by (archived_store_id, archived_finding_id) and is never updated or deleted. |
| `finish_carry_run` | Close one carry, refusing while the run's declared counts and the records it wrote disagree. A partial carry is meant to be a visible disagreement rather than a silent one, so this reports expected_count, imported_count and the rows written, and refuses unless all three agree. |
| `attach_carried_evidence` | Attach an evidence row to a carried finding, the way attach_evidence_to_finding attaches one to a finding. This is the surface the 'ruled-out' and 'repaired' authority rules read: ruling a carried finding out requires evidence collected in the current session, and marking it repaired requires an attached reading taken at a revision that is a descendant of, or equal to, the repair. The attachment is append-only. |
| `record_carried_outcome` | Record what became of one carried finding. Three outcomes, each asserting something about THIS store: 'successor-finding' requires successor_id to name a findings row filed in this session; 'ruled-out' requires at least one evidence row collected in the current session and attached through attach_carried_evidence; 'repaired' requires repaired_sha to resolve in the bound workspace, to be the last commit to change a file the carried finding cites (its primary_files or an attached reading), AND an attached evidence row whose revision is a descendant of, or equal to, it. The fourth outcome, 'archived-terminal', is written by carry_finding alone and is refused here. One current outcome per carried record, and outcomes are never deleted or rewritten. To correct a mistaken one, pass corrects_outcome_id, the id of the current outcome: the new outcome supersedes it under the same rules, and both stay on record. |
| `list_carried_findings` | A compact page of the findings this store carried out of a prior conspectus, with each record's terminal outcome or the word 'undecided'. Default limit 25, hard maximum 100, truncated to the response budget the other list tools observe, with next_cursor when it truncates. symptom and root_cause in full come from get_carried_finding, one record per call. |
| `get_carried_finding` | One carried record in full — symptom, root cause, the archive it came from, the revision it was recorded at, its terminal outcome if it has one, and any outcomes that outcome corrected (corrected_outcomes, oldest first). The compact page comes from list_carried_findings; this is the per-record read. |

### `chorusmith-adapter` (8)

| Tool | Description |
|---|---|
| `get_chorusmith_adapter_catalog` | Return the versioned CodebaseBrief, ReviewBrief, ResearchRequest, Decision, Obligation, and RunManifest adapter registry plus the custody matrix. Amanuensis retains durable-truth and invariant authority; Chorusmith receives typed projection and invocation authority only. |
| `capture_chorusmith_parity_snapshot` | Derive a deterministic parity snapshot for exact authoritative claim, decision, obligation, and evidence IDs, plus the identical human-verification item surface and measured mechanical projection time. Missing or silently excluded records are errors. |
| `plan_chorusmith_adapter_run` | Freeze an AmanuensisRunManifest@1.0.0 against an exact repository commit, typed adapter steps, an independently captured direct-path snapshot, recovery-probe policy, verification-time ceiling, and the non-transferable custody matrix. Only explicitly allowlisted Amanuensis tools may appear. |
| `execute_chorusmith_adapter_step` | Execute exactly the next frozen adapter step by invoking the existing Amanuensis tool handler inside one database transaction. The adapter has no direct domain-table write path, so evidence, depth, authority, and completion invariants remain authoritative and a rejected step rolls back its custody update. |
| `resume_chorusmith_adapter_run` | Resume a durable in-progress or ready adapter run after orchestration loss. Reconcile every landed args/output hash, derive the current domain projection without mutating source truth, append a recovery receipt, and return the exact next step. |
| `verify_chorusmith_adapter_parity` | Before any extraction may advance, compare the orchestrated run with its frozen direct-path baseline on behavior, evidence identifiers, interruption recovery, and verification surface/time. Only a four-axis green report may move the run to verified; failures remain append-only. |
| `export_chorusmith_adapter_artifact` | Project one durable CodebaseBrief, ReviewBrief, ResearchRequest, Decision, Obligation, or RunManifest through its @1.0.0 adapter into an Amanuensis custody envelope containing a Chorusmith PersistArtifactInput-compatible projection. Chorusmith must compute its own native record hash during future ingress; export is append-only, projection-only, and grants no external write authority. |
| `get_chorusmith_adapter_run` | Read one immutable adapter manifest, its ordered landed/pending steps, restart receipts, and parity verifications. This is also the RunManifest@1.0.0 adapter's projection source. |

### `claim-marks` (3)

| Tool | Description |
|---|---|
| `record_claim_mark` | Record a flow mark on one current flow-step claim (a claim keyed <sid>/flow/<slug>/<nn>): kind commit-point (the step after which the flow's effect is kept), crash-point (a step where the process can stop partway; label says what is left half done), exit (a way the flow stops early; label says why, target is a step number of the same flow or 'leaves-flow'), crosses-seam (target is a seam the subsystem is party to) or trigger (what starts the flow; step 00 only). A label is one line of at most 120 characters; a kind takes only the label and target it needs. evidence_id names one evidence row that is code-verified or contract-stated and cites the file the step's claim is about. A mark stands while its claim is current and it is not withdrawn: a closed claim's marks are not current, and its successor records its own. The record is append-only. Returns a receipt. |
| `withdraw_claim_mark` | Withdraw a flow mark that was recorded by mistake, with the reason, without closing its claim: mark_id is the id record_claim_mark returned or get_claims lists. The reason is one paragraph of at most 400 UTF-8 bytes. The withdrawal is a new row and the mark is kept; a withdrawn mark is no longer returned by get_claims, and the same mark can be recorded again. Returns a receipt. |
| `decline_claim_marks` | Declare that a flow has no marks to record, with the reason (for example that it writes nothing, so it has no commit point): the other way to answer the obligation record_claim_mark carries. flow is <sid>/flow/<slug>, without the step number, and has to have a current step claim. The reason is one paragraph of at most 400 UTF-8 bytes. The record is append-only: the newest declination is the one get_claims returns on the flow's steps. Returns a receipt. |

### `claims` (8)

| Tool | Description |
|---|---|
| `add_claim` | Create one current, immutable, epistemically typed claim backed by structured evidence. The Git commit and every evidence SHA must resolve in the target workspace. A claim_key may have only one current version. A key-type or state-container key must be <sid>/<category>/<symbol-slug>, the slug being subject_id lowercased with non-alphanumeric runs collapsed to '-'; a flow key must be <sid>/flow/<flow-slug>/<nn>. |
| `record_claim_challenge` | Record the adversarial pass's outcome for one current claim (spec.md §9.1, Phase 4). outcome ∈ {survived, overturned, superseded}. `challenge` is what would have overturned the claim and where that was looked for, in prose of at least 24 characters; a one-word note is not a challenge. An 'overturned' or 'superseded' outcome must name the claim_validity_events row that closed the claim — invalidate_claim and supersede_claim write it — and 'survived' must not, because nothing was closed. field_note_id optionally links the probe note the pass wrote. The record is append-only: a later pass records a further outcome, it does not edit this one. Every current `<sid>/` claim must carry an outcome before the subsystem may advance to 'mapped'. |
| `get_claim_challenges` | Return the recorded adversarial outcomes for one claim or for every current claim of one subsystem, oldest first. Read-only; the record is append-only, so the last row is the latest reading and the earlier ones are the history. |
| `invalidate_claim` | Close a current claim's validity interval at an exclusive Git boundary while preserving its history. Requires new contradictory evidence and a reason; rejected transitions are transactional. at_sha must be the claim's valid_from_sha or a descendant of it; closing at valid_from_sha records that the claim never held, for a claim that was already false there; a claim that held and later became false closes at the commit that made it false. Returns validity_event_id, which an 'overturned' record_claim_challenge cites. |
| `supersede_claim` | Atomically close a current predecessor and create its successor in the same claim_key at one Git commit. at_sha must be the predecessor's valid_from_sha or a descendant of it; at valid_from_sha the predecessor never held, which corrects a claim that was already imprecise there. The successor id must be new and its supporting evidence must not already support the predecessor. Returns validity_event_id, which a 'superseded' record_claim_challenge cites. |
| `get_claims` | Return typed claims, current by default. subsystem_id returns every claim whose claim_key begins '<subsystem_id>/', matched literally. query_sha performs a Git-ancestry as-of query using exclusive invalidation boundaries; include_historical returns every stored version when query_sha is omitted. Each claim carries marks, the flow marks recorded on it that stand now (none once the claim is closed, and none that were withdrawn), and a flow-step claim carries mark_declination, the newest declaration that its flow has no marks to record, or null. |
| `get_claim_history` | Return every version, evidence link, validity event, and supersession edge for one claim_key. |
| `get_legacy_claim_projection` | Read the non-destructive compatibility projection of legacy entries, evidence, dispositions, findings, and contradictions. Null temporal fields remain null rather than being invented. |

### `code-index` (4)

| Tool | Description |
|---|---|
| `outline_file` | The shape of one source file at a revision, from the code index: its definitions as a nested list (symbol_id, kind, lines, signature, first documentation line), its imports, bytes, lines, blob_sha and parse status. No source is returned. Read a definition with read_symbol, or read the whole file; the index adds to reading and never replaces it. ref_sha defaults to the workspace HEAD and is returned resolved. A file the survey set leaves out (an owner rule, the repository's ignore files or meta sorting) is still read, and the answer carries excluded: {source, rule_id, pattern, reason}. Languages: TypeScript, TSX, JavaScript, Python, Rust, Go, Java, C, C++ and C#; any other file is refused as unsupported-language. |
| `read_symbol` | One definition's source at a revision, from the code index. symbol is a symbol_id, a qualified name or a bare name. One match returns exactly the citeable span's text (leading documentation included) with start_line and end_line, and evidence_args: the location fields of add_evidence (file_path, symbol, ref_sha, line_range). The agent adds kind, which only it can choose; excerpt and note are optional. Several matches return their candidates with lines and no source; line_range (a candidate's lines, N or N-M) picks one occurrence. No match is refused with the nearest symbol_ids. A definition over 400 lines returns its first 400, its nested definitions, truncated: true and no evidence_args: read the whole file or a nested definition to go on. context_lines adds lines before and after the span without changing the citation. A file the survey set leaves out is still read, and the answer carries excluded: {source, rule_id, pattern, reason}. ref_sha defaults to the workspace HEAD. |
| `find_symbol` | Search the code index at a revision. mode definitions (the default) ranks definitions by BM25 over their names split on case and punctuation, qualified names, signatures and doc comments, so a fragment such as Request finds parseHTTPRequest and a word from a doc comment finds its definition. mode references returns the places where query appears as an identifier: they are matched by name only, never resolved, so a row may be a different thing with the same name, and every row carries match: "name". Rows never carry bodies. A definition row carries path, symbol_id, kind, lines and signature: read it with read_symbol, or read the file; a reference row carries path, name, kind, line and match, and no symbol_id: read the file at that line. kind and path_prefix narrow the rows; a definition or reference in a path the survey set leaves out (an owner rule, the repository's ignore files or meta sorting) is left out unless include_excluded is true, and the page is filled before it is cut; when every file under path_prefix is in a language the index does not parse, the empty answer carries status: "unsupported-language". limit defaults to 20. The revision's tree is indexed on first use, and partial: true says the index of that tree is incomplete, so a missing row proves nothing; the next call resumes it. ref_sha defaults to the workspace HEAD. |
| `search_records` | Full-text search (BM25) over the store's records: claims, narratives, explanations, findings, field notes, open questions and vocabulary. Each hit carries kind, id, subject, status and a snippet of at most 240 bytes; open the record with its own reader. A hit is returned only as that reader returns it: claims as get_claims at the workspace HEAD, so superseded, invalidated and inapplicable claims drop out; narratives as get_narratives, the effective row per section and topic, withdrawn keys excluded; explanations as get_explanations, the newest row whose revision the workspace reaches, below its phase not at all; open questions as get_open_questions, open ones; findings, field notes and vocabulary with their status. include_history: true adds the rows those readers leave out, each with the status that says why. A hit is left out only when its subject is itself outside the survey: a file locus on a path the survey set excludes, or a subsystem whose every ledger row is on one; a record that cites both included and excluded evidence is kept, and include_excluded: true restores the left-out hits. The rule is applied before the page is cut, history included. kinds and subject (a subsystem id, or a claim_key prefix) narrow the hits; limit defaults to 20. The index is brought up to date with the store on every call. |

### `codebase-brief` (5)

| Tool | Description |
|---|---|
| `prepare_codebase_brief_source` | Freeze a storage-independent CodebaseBrief source record from one A9 review session plus typed direct constraints, provenance-bound inferred intent, and candidate options. The source is immutable and shared by all mode projections. |
| `compile_codebase_brief` | Compile a versioned review, design, or generative CodebaseBrief from one immutable source. Exact registry IDs are resolved first, lexical ranking is deterministic, model_calls is always zero, and every excluded candidate receives a policy, irrelevance, or budget reason. |
| `get_codebase_brief` | Read one immutable CodebaseBrief projection, its source identity, explicit omissions, deterministic selection trace, and append-only validation records. |
| `lookup_codebase_brief_objects` | Resolve exact candidate IDs in a frozen CodebaseBrief source through the local registry. This path is deterministic, preserves source objects byte-for-byte, and performs zero model calls. |
| `validate_codebase_brief` | Validate a stored or caller-supplied CodebaseBrief 1.0.0. Semantic checks reject erased epistemic kinds, category drift, duplicate accounting, and any source candidate missing from both selected content and explicit omissions. |

### `compare` (1)

| Tool | Description |
|---|---|
| `compare_conspectuses` | Diff two Amanuensis memory.db files structurally. Useful for comparing a local vs. cloud autoprogress run of the same codebase, or before/after a methodology change. Paths point at the memory.db files directly, not at storage directories. Returns a JSON summary; if write_to is set, also renders the diff as a markdown page at that path. |

### `composition` (10)

| Tool | Description |
|---|---|
| `plan_composition_run` | Create an immutable fan-in manifest for artifacts, commits, tests, A7 review results and, optionally, records (a narrative:<id> or explanation:<id> the worker was asked to write). Every item declares its verification object and target commit; integral items bind to the exact currently assembled HEAD, and impacted seams require named concern coverage. |
| `dispatch_composition_item` | Dispatch one expected composition item with an explicit unit or integral-HEAD verification object. Integral items remain unavailable until unit fan-in has admitted the separate integral lane. |
| `land_composition_item` | Land a worker observation exactly once without trusting its success label. A separate scorer checks the expected artifact, record, commit, test identity/SHA/exit, or terminal A7 aggregation against durable state. |
| `score_composition_item` | Independently score a landed item against its immutable manifest and durable repository/conspectus state. A success message without the expected artifact or commit becomes scored-fail. |
| `dispatch_integral_verification` | After exact passing unit fan-in, dispatch the sole composition-scoped lane over the assembled HEAD, expected integral checks, and every impacted seam's selected concerns. Missing, failed, or deferred unit work halts here. |
| `land_integral_verification` | Land immutable proof coordinates from a clean checkout of the assembled HEAD. Test and review results still land as their separately expected integral composition items. |
| `score_integral_verification` | Verify that the integral lane used the exact assembled HEAD/tree in a clean worktree. A mismatched or dirty checkout blocks composition before final fan-in. |
| `record_composition_deferral` | Record a composition concern as an immutable RED deferral with an existing open blocking obligation as its named destination. A source phrase alone cannot discharge the concern. |
| `reconcile_composition_run` | Append a reconciliation that reports expected, dispatched, landed, scored, passed, failed, and deferred N. Green requires exact item fan-in, no deferrals, and a passing clean integral lane; missing work remains RED rather than counting as less data. |
| `get_composition_run` | Read the immutable composition manifest, verification-object custody, seam concerns, named deferrals, integral checkout proof, and every fan-in reconciliation for one assembled HEAD. |

### `concerns` (3)

| Tool | Description |
|---|---|
| `list_concerns` | Return concern codes with status, origin, the territory each was seeded from and the probe that tests it. Use status_filter='active' to get the working checklist; 'retired' and 'merged' are excluded by default only if a filter is passed. |
| `add_concern` | Add a concern to the calibrated checklist. origin='seeded' for concerns derived from territory map; 'discovered' for those found mid-survey. Use codes like CC-1 (cache coherence #1), SC-3 (seam contract #3). territory is the id of the territory of concern-territories.md the concern was seeded from (T1, T2, …) and probe is the codebase-specific check that tests it, in at most 1200 bytes; adding a code again updates them when given and keeps them when not. |
| `retire_concern` | Retire a concern or merge it into another. For action='merge', provide merged_into. Retiring records a final state — it does not delete the row, so historical dispositions keyed on this code remain readable. |

### `contradictions` (3)

| Tool | Description |
|---|---|
| `add_contradiction` | Record a contradiction between two findings. Use when the same file/symbol is implicated in findings whose classifications or severities are logically incompatible. conflict_type: 'classification-conflict', 'severity-conflict', etc. Leaves the contradiction as 'unresolved' until resolve_contradiction is called. |
| `resolve_contradiction` | Apply an evidence-backed resolution to a contradiction and append its proof history. Non-unresolved resolutions require structured evidence collected in the active session, attached to one of the contradictory findings, plus a rationale. scope_note is additionally required for scope-distinction. |
| `get_contradictions` | List contradictions. resolution_filter defaults to 'unresolved'; pass 'all' to return every row regardless of status. |

### `crosswalk` (13)

| Tool | Description |
|---|---|
| `stage_crosswalk_entity` | Stage a provenance-bearing code claim, external claim, concern, decision revision, or method endpoint. A unique normalized label resolves as distinct; a collision stays pending and cannot receive relations or enrichment until explicit same-as or distinct resolution. |
| `resolve_crosswalk_identity` | Resolve one normalized-label collision as same-as or distinct with supporting evidence and rationale. Same-as adopts the candidate's canonical identity and writes a typed relation; distinct preserves both definitions and negative criteria. |
| `add_crosswalk_property` | Add one immutable, provenance-bearing property to a resolved endpoint. A property copied from another endpoint is accepted only when both resolve to the same canonical identity; analogy and name similarity never confer inheritance. |
| `add_crosswalk_relation` | Add a current relation from the finite supports/contradicts/refines/analogous-to/applies-to/derived-from/supersedes vocabulary. Both identities must be resolved; positive and negative criteria plus validated provenance are mandatory. |
| `add_crosswalk_counterevidence` | Attach immutable counterevidence to a relation without averaging it into consensus or editing the relation. Counterevidence remains visible with its historical relation even after a successor changes current authority. |
| `supersede_crosswalk_relation` | Create an evidence-bearing successor relation over the same endpoints and close the predecessor's validity interval. Prior claims and counterevidence remain immutable and readable. |
| `plan_method_qualification` | Freeze a Collatio-compatible qualification plan for a resolved method: authorized scope, falsifiable metric prediction, baseline/positive/negative/scramble/inconclusive controls, production red gates, exact result custody, and target unattended policy key. |
| `land_method_qualification` | Land one durable qualification result whose JSON content exactly matches the frozen artifact name/schema, measured prediction value, control outcomes, red-gate firings, reconciliation counts, and limitations. Landing re-reads and hashes the artifact and never self-awards pass status. |
| `score_method_qualification` | Mechanically score a landed method result against its frozen prediction, exact graded-control set, every red-gate proof, custody counts, and artifact/result read-back. Any failed axis yields failed qualification. |
| `activate_qualified_method` | Activate a method at its frozen unattended-policy destination. SQLite rejects direct or handler writes unless the matching qualification passed prediction, controls, red gates, custody, and read-back. |
| `project_crosswalk` | Create an immutable Crosswalk 1.0.0 projection with exact endpoint and relation identities, typed relation counts, unresolved identity/contradiction counts, counterevidence, history, and active qualified methods. |
| `verify_crosswalk_projection` | Read a stored or caller-supplied crosswalk projection back against durable state on independent state, exact coverage/count, and semantic content axes. |
| `get_crosswalk` | Read the full crosswalk projection or one endpoint with its identity resolution, properties, typed relations, and open counterevidence counts. |

### `dashboard` (2)

| Tool | Description |
|---|---|
| `get_hot_subsystems` | Return the most-accessed subsystems over the last 7 days, weighted by recency. Reads from the hot_subsystems view. |
| `get_dashboard` | Return a high-level project overview: project key, canonical branch, SHAs, subsystem counts, open bugs, stale entries, scoped files with how many were examined and how many are still unread candidates, unread_on_mapped (the unread candidates on mapped subsystems: files added after the pass that mapped them, or missed by it; drift that get_stale_backlog lists as owed, never a reason to demote the subsystem), open field notes, unresolved contradictions. The ledger counts are over the survey set: a ledger row on a path the survey leaves out is inactive, counted only as inactive_ledger_rows. excluded_paths counts, by source (gitignore, user, meta), the paths the last reconciliation recorded as excluded: the tree's paths it left out, and any ledgered or evidence-cited path the tree no longer carries that its rules still exclude, whose rows stay inactive (detect_changes's scope.excluded counts the tree's alone) and unsorted_paths the survey paths no sorting row covers; unclassified_paths counts unledgered paths over the survey set. outside_survey names the subsystems whose ledger rows are all on excluded paths, and the seams with an endpoint among them; none of them owes survey work. |

### `decisions` (8)

| Tool | Description |
|---|---|
| `draft_decision_revision` | Create an immutable draft decision revision from qualified design advice or direct human/system authorship. Desire sources, selected option, rejected alternatives, constraints, consequences, falsifiers, premises, and code links are mandatory custody; a rejected or accepted decision can only be reconsidered as a new revision. |
| `accept_decision_revision` | Accept one draft revision only through an explicit human or owning-system authority event whose scope covers this decision. Acceptance names the actor, authority source, and reason; an accepted predecessor becomes superseded without losing history. |
| `reject_decision_revision` | Reject one draft through explicit human or owning-system authority. The proposal, alternatives, evidence, and reason remain immutable and queryable; reconsideration requires a successor revision. |
| `invalidate_decision_revision` | Invalidate accepted decision authority without editing its premises. New evidence or an applied impact run is required, history remains readable, and a blocking decision-review obligation is created. |
| `detect_decision_impacts` | Compare an applied A2 impact artifact with every accepted decision's typed claim, evidence, and code premises. Matches append an impact event and create a blocking decision-review obligation; accepted history is never silently rewritten. |
| `get_decision` | Read a decision's complete immutable revision and authority-event history, rejected and superseded alternatives, current authority pointer, and open review obligations. |
| `project_decision_revision` | Create a portable CodebaseDecision 1.0.0 projection for Chorusmith session custody. It carries desire sources, authority events, alternatives, consequences, falsifiers, premises, and source-owned acceptance without transferring decision authority. |
| `verify_decision_projection` | Read a stored or caller-supplied portable decision projection back against durable source state. State, exact required-field coverage, and semantic content must all agree; dropping desire source, acceptance authority, alternatives, or falsifiers turns red. |

### `design-session` (6)

| Tool | Description |
|---|---|
| `plan_design_session` | Plan exactly three independent immanent, adversarial, and speculative architecture lenses over review/design/generative projections of one CodebaseBrief source. Human-origin desires, exclusive conflicts, context profiles, model-family diversity, and no-deliberation fan-in are frozen before dispatch. |
| `dispatch_design_lens` | Dispatch one frozen design-lens packet. Packets contain only that lens's controlled CodebaseBrief sections and human-origin desires, never another lens output; all three must dispatch before any can land. |
| `land_design_lens` | Land one independent lens's option matrix contribution. Every option names what it preserves, rejects, enables, and forecloses plus migration cost, reversibility, visible evidence, gaps, falsifiers, and research needs. Decision or acceptance fields are forbidden. |
| `aggregate_design_session` | Mechanically aggregate exact three-lens fan-in without a deliberation round. Preserve option-field and preference disagreements; furnish an advice-only lean only with an independent strict majority, decisive evidence, and no unresolved mutually exclusive or highest-priority desire. |
| `prepare_design_evaluation_packet` | Create a content-checked blind evaluation packet for clean, marker-only, treated, or null design artifacts. The returned packet omits condition, session, lens, provider, and model identities; lens contributions are anonymously relabeled and surviving canary terms halt delivery. |
| `get_design_session` | Read a design session's immutable desire and lens manifests, controlled packets, independent outputs, preserved disagreements, option matrix, advice-only or underdetermined result, and blinded evaluation-packet metadata. |

### `diagnosticity` (5)

| Tool | Description |
|---|---|
| `open_diagnosticity_matrix` | Open an Analysis of Competing Hypotheses matrix when two or more concerns could independently explain the same symptom in a subsystem. Per Heuer/concern-seeding.md: enumerate concerns without pre-ranking, evaluate each piece of evidence against each concern row-wise, and rank by inconsistency — reject the concern with the most contradicting evidence first. |
| `record_diagnosticity_verdict` | Record the verdict for a single cell (one concern × one evidence row). Verdict ∈ {consistent, contradicts, irrelevant, ambiguous}. Evidence consistent with all competing concerns has zero diagnostic value; evidence that contradicts only one has maximum diagnostic value. |
| `resolve_diagnosticity_matrix` | Close a matrix with an outcome. 'resolved' requires a leading_concern (winner after inconsistency ranking); 'unresolved-competition' is allowed when the evidence does not disambiguate. linchpin_note documents fragile evidence the resolution depends on. |
| `get_diagnosticity_matrix` | Return a fully-populated matrix: the session row, its competing concerns, its evidence rows, and every cell's verdict. Used by the materializer to render the matrix as a table. |
| `list_diagnosticity_matrices` | List matrices, newest first. Filter by outcome ('open', 'resolved', 'unresolved-competition') or subsystem. |

### `dispatch` (3)

| Tool | Description |
|---|---|
| `log_dispatch` | Record a sub-agent dispatch. Use role ∈ {mapping-agent, memory-auditor, explore, custom}. file_path points to the dispatch record (e.g., _meta/prompts/<timestamp>-<role>-<seq>.md). Status starts as 'dispatched'. |
| `complete_dispatch` | Mark a dispatch complete. artifacts_written is a JSON array of paths the sub-agent wrote to. |
| `get_dispatch_history` | List dispatch records, newest first. Filter by session_id; omit to get the global history. |

### `dispositions` (3)

| Tool | Description |
|---|---|
| `set_disposition` | Record how a concern applies to a subsystem. Every disposition must carry evidence_ids (at least one recorded evidence row, attached as it is written), evidence (file:symbol@sha), evidence_quality (no stronger than the strongest attached row's kind), a rationale, and the pass that produced it. ref_sha and every attached row's revision must resolve to a commit in the bound workspace. This is the primary DB analog of the subsystem survey's Concern Disposition Table. |
| `get_dispositions` | Return dispositions. Filter by subsystem_id, concern_code, or both. Omit both to return everything (useful for adversarial review across the conspectus). |
| `get_concern_coverage` | Return the concern × subsystem matrix (active concerns × registered subsystems) with current disposition or '—' for unexamined cells. Used to produce the materialized heatmap. |

### `evaluation` (7)

| Tool | Description |
|---|---|
| `plan_evaluation_program` | Freeze a multi-repository operating-envelope program with at least two repository strata, explicit inclusion/exclusion and known outcomes, per-metric MDE/step/stopping rules, all eight control roles, at least two substrate-generated replicates per condition, rubric framing, and unsupported languages/scales/shapes/decision classes. |
| `land_evaluation_result` | Land one preregistered replicate with exact metric denominators, excluded-observation custody, input/determinism delivery proof, baseline headroom, rubric-category exposure checks, limitations, and—when used—raw, chance, and chance-corrected agreement together. Negative observations with failed delivery or no headroom remain instrument-undetermined. |
| `review_evaluation_alternatives` | Record an independent adversarial alternative-explanation pass for one valid landed treatment replicate. Positive operating-envelope support requires every treatment replicate's review to survive; explained-away and underdetermined reviews remain blocking. |
| `publish_operating_envelope` | Publish only after exact multi-repository fan-in. Derive efficacy separately for every repository/mode/context/model-runtime stratum from baseline, null, stronger control, treatment, ablation, test-retest, and two-sided sensitivity replicates. Program-level pooled efficacy claims, duplicate replicate assignments, subgroup verdict overrides, and positive claims lacking survived alternative review are rejected. |
| `rebaseline_operating_envelope` | Create an immutable successor report when a detector-version or detector-digest mismatch makes comparison out-of-band. The source report is preserved; the successor is a measurement correction, not an efficacy or repository-regression verdict. |
| `verify_operating_envelope` | Re-derive a published operating envelope from durable per-replicate results and verify state, exact stratum coverage/no-pooling, and semantic content. A caller-supplied report is a validation-only fault-injection surface. |
| `get_evaluation_program` | Read one immutable evaluation manifest, every repository-stratified replicate and instrument state, plus the published evidence-backed operating envelope when present. |

### `evidence` (6)

| Tool | Description |
|---|---|
| `add_evidence` | Record a structured code citation. file_path + symbol + line_range + ref_sha uniquely anchor a piece of observed behavior; kind captures how solid the observation is. ref_sha must resolve to a commit in the bound workspace and is stored resolved, because every reader reports a recorded citation as revision-bound. file_path must exist at ref_sha. line_range is N, N-M or a comma-separated list, inside the file at ref_sha. excerpt must appear in those lines (whitespace ignored; '...' marks an elision). With the code index on and a file in a language it parses, symbol must name a definition at ref_sha (a symbol_id, a qualified name, or a bare name naming one definition; read_symbol's evidence_args gives the location fields): the row stores the canonical symbol_id and is anchored to the definition, every span of line_range must lie inside the definition's citeable span, excerpt must be the definition's own text, and an omitted line_range is filled with the span. A symbol naming several definitions needs a line_range inside exactly one; a symbol naming none is refused with the nearest symbol_ids, and a free-text label belongs in note. Without a symbol, in another language, or with the index off, the row is written unanchored; when a symbol was given and no anchor written, the answer says anchored: false and anchor_reason (unsupported-language, index-off, not-utf8, too-large, grammar-unreadable, file-absent or another reason the index cannot read the file), since the symbol was not checked. Returns the evidence id to be attached to dispositions/findings/diagnosticity cells. |
| `attach_evidence_to_disposition` | Link an evidence row to a disposition with a role (supports / contradicts / linchpin / compensating). Idempotent — repeated calls just update the role. |
| `attach_evidence_to_finding` | Link an evidence row to a finding with a role (symptom / root-cause / fix-anchor / fix-verification / compensating). verify_finding_fix requires fix-verification. |
| `get_evidence` | Fetch evidence rows. Filter by id, file_path, kind, ref_sha, or any combination. Returns the full row with collected_at timestamp. |
| `get_disposition_evidence` | Return all evidence rows attached to a disposition, including role. |
| `get_finding_evidence` | Return all evidence rows attached to a finding, including role. |

### `explanations` (3)

| Tool | Description |
|---|---|
| `record_explanation` | Record an explanation of a subsystem or of the project (its purpose or its account), written from the evidence cited. A purpose is one paragraph of at most 400 UTF-8 bytes; an account is prose and lists of at most 4096 bytes. There is no minimum length and one evidence row is enough; at most 64 may be cited, since a read serves them all. Refused for text the pages' orientation lint would withhold (survey-status language, or a count fraction such as 12/35), for a subsystem that has not been read to 'structural' and for a project account while no subsystem has been (the project's purpose is its thesis and is accepted at any status), for evidence that is missing, rests only on names and patterns, or has no file in the subsystem's ledger. The record is append-only: a correction is a new row, which may share the earlier row's commit. Returns a receipt and does not echo the body. |
| `decline_explanation` | Declare that no explanation is written for a subsystem or project slot, with the reason: the other way to answer the obligation record_explanation carries. The reason is one paragraph of at most 400 UTF-8 bytes, refused if the pages' orientation lint would withhold it, and declining is a real answer that has to be said out loud rather than left as silence. It applies the same subject conditions as record_explanation. It is accepted whether or not an explanation is already recorded: the newest row is the effective one. The record is append-only. Returns a receipt and does not echo the reason. |
| `get_explanations` | Read the explanations recorded for a subsystem or for the project (its purpose and its account). For each slot it returns the state (recorded, declined or not-recorded), whether the revision was checked against the bound workspace, the effective row (id, disposition, body, ref_sha, session_id, recorded_at, evidence_ids) or null, and how many earlier rows are kept. The effective row is the newest whose ref_sha the workspace still reaches; a subsystem that has not been read to 'structural' reads not-recorded whatever rows exist, the project's account reads the same while no subsystem has been (its purpose reads at any status), and so does a slot whose newest row was withdrawn by a reset. A project purpose copied in by the import reads as recorded, with the disposition 'imported' on its row. Every body is authored by a model and is served whole; model_calls is 0. It needs no session and writes nothing. |

### `field-notes` (3)

| Tool | Description |
|---|---|
| `add_field_note` | Record a peripheral observation the phase structure did not ask for. Categories: pattern (recurrence), anomaly (deviation), connection (cross-subsystem), tension (local correctness vs. global coherence), candidate-concern (pattern that might warrant a new concern code). |
| `get_field_notes` | List field notes, newest first. Filter by category and/or follow_up ('open', a finding ID, or 'dismissed'). limit defaults to 50. |
| `resolve_field_note` | Attach a resolution to a field note: a finding ID if it was promoted to a confirmed finding, or 'dismissed' if it was determined not to be relevant. Leaves 'open' for the default pending state. |

### `files` (3)

| Tool | Description |
|---|---|
| `add_files_to_scope` | Append or update file ledger rows for a subsystem. Each file gets a why_in_scope rationale and an optional classification. A new row without one is 'candidate'; an existing row without one keeps its classification and its ref_sha, so re-adding an examined file neither makes it unread nor vouches for it at a newer commit. ref_sha anchors the observation to a specific commit; a name such as HEAD is resolved to its commit. A row already marked stale keeps its ref_sha, because only clear_staleness records the re-examination that discharges staleness; its other fields are updated, and the response lists it under held_stale. |
| `update_file_classification` | Transition a scoped file to a new classification (e.g., candidate → examined). Updates examined_at when the new classification is 'examined'. An optional ref_sha moves the row's revision (a name such as HEAD is resolved to its commit); on a stale row that is refused, since clear_staleness is what records a re-examination. |
| `get_subsystem_files` | List the file ledger for a subsystem. classification_filter narrows to e.g. 'examined' or 'candidate'. |

### `findings` (7)

| Tool | Description |
|---|---|
| `add_finding` | Record a confirmed finding. finding_id conventionally looks like 'B01-1' (subsystem code + sequence). primary_files is a JSON array of file:symbol@sha references. business_context explains why this is (or isn't) a real bug in domain terms. ref_sha is the revision the finding was read at: it must resolve to a commit in the bound workspace, is stored resolved, and is the revision the opening resolution event is placed at. A finding_id that a carried record already holds as its archived id is refused, because a live finding with that id would answer references to the archived one. |
| `update_finding_status` | Change a finding's coarse compatibility status. A transition to fixed requires fix_location + fix_sha, where fix_sha is the commit that changed the file fix_location names, and creates fixed-pending-verification; it never creates verified-fixed. Use verify_finding_fix with post-fix evidence for that. Overturning to ruled-out requires new disproving evidence attached in the current session. |
| `update_finding_severity` | Re-grade a finding's severity, for example when an adversarial pass finds the defect narrower or wider than first judged. Requires a rationale and ref_sha, the revision the re-grade was judged at; describe_locus with as_of_sha reports the grade that stood at that revision. The grade every projection sorts and filters on changes, and the re-grade is appended to finding_severity_events with the grade it replaced; earlier grades are never rewritten. |
| `verify_finding_fix` | Promote a fixed-pending-verification finding to verified-fixed. The evidence must be attached to the finding, collected in the active session, and repository-bound to the fix commit or one of its descendants. Historical events remain append-only. |
| `get_finding_resolution_history` | Return the append-only resolution history for one finding, including pending repairs, verification evidence, reopenings, and superseded verified states. |
| `get_findings` | List findings with optional filters (subsystem_id, severity, status). primary_files is returned as a JSON-parsed array. |
| `get_finding_summary` | Return per-subsystem roll-up, distinguishing fixed-pending-verification from verified-fixed. |

### `git` (3)

| Tool | Description |
|---|---|
| `get_git_state` | Return the stored git baseline (canonical branch, onboarding SHA, last-checked SHA, detected branches). |
| `set_git_state` | Create or update the git baseline. On first call, onboarding_sha and canonical_branch are required. Subsequent calls may update any subset of fields. detected_branches is an array; stored as JSON. |
| `detect_changes` | Reconcile the file_ledger against the survey set at current_sha: the tree minus the paths its own ignore files match, the paths the owner excluded and the paths sorted as meta, with the owner's include rules winning. Mark drifted and absent entries stale, rewrite scope_gaps, update last_checked_sha, and record the reading as one append-only scope_reconciliations row carrying its counts, its witness digests (tree, ledger, scope rules, exclusions) and the excluded paths with their source. The response's scope gives the mode, the survey set's size, the excluded counts by source and the unsorted paths; excluded_with_rows lists ledger rows on excluded paths, which are kept and owe nothing; records_citing_excluded counts the records that still cite an excluded path. The advance to 'mapped' and materialize_docs both refuse a store with no standing reconciliation. Requires the target workspace to be a git repo the server can shell out to. |

### `impact` (3)

| Tool | Description |
|---|---|
| `predict_change_impact` | Compute and durably record an explainable predicted diff before comparison or invalidation. Uses rename-aware Git changes, file-ledger mappings, claim/finding evidence, xrefs, seams, and open obligations. Explicit gaps can emit a non-executing discovery request; this tool never calls a model. |
| `get_change_impact` | Read a durable predicted-diff artifact and its current application state. Optional object_type/object_id filters return the exact traversable reason path for one impacted object. |
| `apply_change_impact` | Atomically apply a previously recorded prediction: create structured git-change evidence, close every still-current predicted claim at head_sha, append validity events, and retain the immutable predicted artifact for audit. |

### `import` (2)

| Tool | Description |
|---|---|
| `import_artifact_bodies` | Copy every file an earlier version had the survey write by hand (onboarding report, entry point, master plan, findings index, concern checklist, field notes, subsystem surveys, seam assessments, dispatch prompts) into the store, as written: for each registered row of those kinds not yet imported, the file's bytes under storage, their sha256, the registered hash and whether the two still match. A missing file, a path outside storage or bytes that are not UTF-8 are reported and imported as nothing; the rest are imported. Then, with the materializer's own functions, it copies the thesis of entry-point.md in as the project's purpose (disposition 'imported', no evidence), the codebase line of the onboarding report as the project's name, and its runtime boundary table as runtime boundaries (origin 'imported'), each only where nothing is recorded yet. Nothing else is parsed: no claim, concern or narrative is created. No file is written, moved or deleted. Running it again imports nothing new. dry_run reports what would be imported and writes nothing. Requires an active session. |
| `get_imported_artifacts` | Read the files import_artifact_bodies copied into the store: for each, its path, kind, subsystem, size, sha256, the hash it was registered with, whether the two match (hash_matches 1 or 0; 0 means the file was edited after it was registered), the registered revision and date, when it was imported, and the withdrawal a subsystem reset appended, if any. Filter by kind, subsystem_id or path. The bodies are left out unless include_body is true. Every body was written by a model in an earlier version and is not tied to evidence. It needs no session and writes nothing. |

### `learning` (8)

| Tool | Description |
|---|---|
| `extract_learning_outcome` | Freeze a completed agent, review, or design session outcome as an exact planned → produced → accepted → later-invalidated artifact ledger. Every artifact has typed provenance, state prefixes reconcile mechanically, and supported invalidations must match current durable state. |
| `propose_learning_lesson` | Create an immutable candidate in exactly one corpus, retrieval, method, research, or user-preference channel from a completed outcome extraction. Channel-specific epistemic kinds and evidence are enforced; preferences require a matching named human statement and exact scope. Every candidate carries an executable rollback trigger, action, preservation set, and affected-future-run selector. |
| `qualify_learning_lesson` | Mechanically score a candidate against frozen evidence and a minimum effect. Method lessons additionally require treatment-versus-clean or ablation evidence plus an A14 qualification that passed read-back; preference lessons require scored confirmation by their named human source. A failed score remains candidate and cannot activate. |
| `stage_learning_policy` | Stage one qualified lesson as the next immutable policy version. Configuration must exactly match the qualified candidate; a successor must name the currently active lesson, and method learning additionally requires the matching A14 unattended method activation. |
| `verify_learning_policy` | Read a staged policy through the runtime representation, activate it transactionally, supersede prior lesson and policy history, then read the active next-run policy again on independent state, coverage, and content axes. Any mismatch rolls the entire activation back. |
| `audit_learning_policy` | Re-read one active learning policy through the same registry consumed by future runs and append a state/coverage/content audit. observed_policy is a validation-only fault-injection surface; it never mutates policy. |
| `get_learning_policy` | Return the active, read-back-verified policy representation consumed by future runs for one key, or null when no qualified lesson is active. |
| `get_learning_ledger` | Read the typed distillation ledger. Without lesson_id it returns extraction, lesson, and active-policy summaries; with lesson_id it returns immutable provenance, evaluation, event history, rollback plan, and every policy version. |

### `locks` (3)

| Tool | Description |
|---|---|
| `acquire_lock` | Acquire a write lock on an artifact path (relative to project storage). Used by the coordinator to serialize sub-agent writes to the same artifact. ttl_minutes defaults to 15. Returns {ok:true} on success, or {ok:false, held_by, expires_at} when the artifact is already locked. |
| `release_lock` | Release a write lock. Only the holder may release it. Safe to call even if no lock exists. |
| `get_active_locks` | Return all currently held (non-expired) locks. Reads from the active_write_locks view. |

### `locus` (3)

| Tool | Description |
|---|---|
| `describe_locus` | Return what the conspectus records about one file, symbol, subsystem, or term: its standing — what the record authorizes and what it cannot justify — followed by the recorded account. Reads only; makes no model call and generates no text. An unknown locus returns a standing state, not an error. Pass `sections` to choose exactly which account sections to return; omit it for the default set. The response is bounded: what does not fit is declared in `omitted[]` with an exact count, never dropped silently. |
| `get_attention` | Return what the conspectus records as unresolved: open findings and regressions, repairs awaiting verification, records where two credible accounts still stand, open questions, unverified suspicions, knowledge the repository has moved under, and per-subsystem measures. Every item carries an operational label whose meaning is fixed by the reader's guide. Reads only; makes no model call and generates no text. Pass `scope` to narrow to one subsystem id or one repository path prefix. The response is bounded: what does not fit is declared in `omitted[]` with an exact count, never dropped silently. |
| `get_history` | Return what the conspectus records as concluded about one locus or one finding: resolution events, claim supersessions and validity events, resolved contradictions, answered or dismissed questions, closed leads, and the sessions that cite the subject. Newest first, one page. Exactly one of `locus` or `finding_id` is required. Reads only; makes no model call and generates no text. The response is bounded: what does not fit is declared in `omitted[]` with an exact count, never dropped silently. |

### `logging` (3)

| Tool | Description |
|---|---|
| `log_access` | Record that an entry was loaded or read (for access-heat tracking). trigger is free text like 'phase-3 read' or 'xref from B-02'. entry_tier ∈ {0, 1, 2}. |
| `log_query` | Record a human query and which of the seven fields the answer drew on (what, why, how, when, where, see-also, confidence). tier_reached is the deepest tier the agent had to load (0–3). Used to compute field demand for adaptive compression. |
| `get_field_demand` | Return demand ranking across the seven fields (what, why, how, when, where, see-also, confidence). Used to prioritize what gets preserved during Tier 2 → Tier 1 compression. |

### `materialize` (2)

| Tool | Description |
|---|---|
| `materialize_docs` | Render synchronized self-contained HTML and Markdown conspectus views inside the bound project storage, returning html_entrypoint as the primary human reading surface, then read both formats back independently on state, coverage, and content axes. clean_publish=true renders in isolation and promotes only when every axis is green; a red run leaves the previous output untouched and records mismatches without altering durable truth. Refuses before rendering when the store has no standing reconciliation at HEAD, or when the standing one reports tracked paths with no ledger row or ledger rows the tree no longer carries: run detect_changes and assign or exempt every path it reports first. In sorted mode it also refuses while the standing reconciliation reports survey paths no sorting row covers: sort them with record_scope_sorting and run detect_changes again. |
| `verify_materialized_docs` | Read back existing HTML and Markdown projections inside the bound project storage without rendering or repairing them. Records state, coverage, and content mismatches as an auditable verification run and returns the HTML entrypoint; durable source truth is read-only. |

### `narratives` (3)

| Tool | Description |
|---|---|
| `record_narrative` | Record a narrative: the survey's prose about a subsystem (structure, concern-reasoning or challenge) or about the project (repository-shape, runtime, stateful-entities, concern-calibration, start-here or survey-plan), written from the evidence cited and bound to a revision. A subsystem section is written once the subsystem has reached its rung ('scoping' for structure, 'concerns' for concern-reasoning, 'adversarial' for challenge); a project section has none. The body is prose and lists of at most 8192 UTF-8 bytes with no heading or table line; use topic (a short title of at most 120 characters, empty for the section's single body) to name one part of a section. It is refused for text the pages' orientation lint would withhold (survey-status language, or a count fraction such as 12/35), for evidence that is missing or does not exist, and, for a subsystem, for evidence that names no file in its ledger; survey-plan needs no evidence and at most 64 rows may be cited. The record is append-only: the newest row per subject, section and topic is the effective one, and a correction is a new row. Returns a receipt and does not echo the body. |
| `decline_narrative` | Declare that no narrative is written for a subsystem or project section, with the reason: the other way to answer the obligation record_narrative carries. The reason is one paragraph of at most 400 UTF-8 bytes, refused if the pages' orientation lint would withhold it, and declining is a real answer that has to be said out loud rather than left as silence. It applies the same subject, section and rung conditions as record_narrative. It is accepted whether or not a narrative is already recorded: the newest row per subject, section and topic is the effective one. The record is append-only. Returns a receipt and does not echo the reason. |
| `get_narratives` | Read the narratives recorded for a subsystem or for the project, optionally for one section. Returns the effective row for each section and topic (id, section, topic, disposition recorded or declined, body, ref_sha, session_id, recorded_at, evidence_ids), ordered by section as the contract lists them, and how many section-and-topic keys were withdrawn by a reset and are owed again. With history it also lists the rows that are not effective, newest first, without their bodies. Every body is authored by a model and is served whole; model_calls is 0. It needs no session and writes nothing. |

### `open-questions` (4)

| Tool | Description |
|---|---|
| `record_open_question` | Record something the agent could not answer without human input. In autoprogress mode (cloud runs), use this instead of pausing for human review: log the question, log the assumption you proceeded with, and continue. A human reviewer later works through the queue via get_open_questions and closes each one via resolve_open_question. Always populate what_assumed when the agent proceeded on an assumption — the reviewer needs to know what to check. |
| `get_open_questions` | Return open questions. resolution_filter defaults to 'open' so the human reviewer sees only outstanding items; pass 'all' to see everything including resolved/dismissed history. |
| `resolve_open_question` | Close out an open question. 'answered' requires `answer`; 'dismissed' is for questions no longer relevant (e.g. scope narrowed); 'superseded' is for questions folded into a later question that gives the same information. |
| `get_autoprogress_mode` | Return whether the server is running in autoprogress mode. The coordinator should call this at the top of every phase gate: if autoprogress is on, do NOT pause for human review — record any blocking question via record_open_question and proceed. The mode is set via the AMANUENSIS_AUTOPROGRESS environment variable when the server is launched. |

### `project` (5)

| Tool | Description |
|---|---|
| `get_project_info` | Bind or verify this connection using the absolute workspace directory from the chat environment. Return the current project key, workspace, storage directory, DB initialization and git baseline. If unbound, supply workspace before any other project tool; a different workspace is refused. |
| `start_session` | Begin a new survey session. Intent is free text like 'onboarding', 'survey B-01', 'refresh'. Returns a session_id used to tag dispositions, findings, field notes, and access/query logs. |
| `get_session` | Return the stored metadata for a session. If no session_id is provided, returns the most recently started session. |
| `end_session` | Mark a session ended with an outcome ('completed', 'deferred', 'superseded', etc.). Not required — sessions are still valid while open — but closing them makes the activity log legible. |
| `list_sessions` | List sessions, newest first. Filter by state ('active' = not ended, 'ended' = ended, or omit for all). |

### `project-records` (7)

| Tool | Description |
|---|---|
| `record_project_profile` | Record the project's name, bound to a revision: the replacement for the codebase line of the onboarding report. The name is one line of at most 120 characters. The record is append-only: the newest row is the effective name, and a correction is a new row. Returns a receipt. |
| `record_layer_order` | Record how the published pages lay the codebase out: the order of its layers, top first, and the principle that order follows. Weigh the orderings this codebase could take (request flow, ownership of what subsystems share, build or dependency order, lifecycle, or one the code suggests) before choosing. principle is one line of at most 120 characters naming the chosen ordering; reason is one paragraph of at most 400 bytes saying why it suits this codebase; considered lists 1 to 8 orderings set aside, each {principle, verdict}. layers names every layer the subsystems record, once each, top first, as {layer, name}: layer is spelled as the subsystems record it and name is a display name of at most 40 characters. labels is optional: {subsystem_id, label}, a tile label of at most 24 characters per subsystem; a subsystem with none prints its full name. The record is append-only: the newest row is effective, so a correction is a new row. Returns a receipt. |
| `get_layer_order` | Read the effective layer order: {recorded, id, principle, reason, considered, layers (top first, each {layer, name}), labels ({subsystem_id, label}), ref_sha, session_id, recorded_at}, and how it stands against the subsystems now: layers_not_ordered (layers a subsystem records that the order does not name), layers_no_longer_recorded, and subsystems_without_label. With none recorded, {recorded: false, layers_now}. Every field is authored by a model and is served whole; model_calls is 0. It needs no session and writes nothing. |
| `record_runtime_boundary` | Record one crossing between runtimes on the runtime boundary map: from_runtime (with its from_language), to_runtime and the mechanism of the crossing, with notes and the evidence it was read from. Each of from_runtime, from_language, to_runtime and mechanism is one line of at most 120 characters with no '\|'; notes is one line of at most 400 UTF-8 bytes. At least one evidence row is required and at most 64 may be cited. The record is append-only: the newest row per (from_runtime, to_runtime, mechanism) is the effective one, so a correction is a new row, and withdraw_runtime_boundary removes an edge. Returns a receipt. |
| `withdraw_runtime_boundary` | Withdraw a crossing from the runtime boundary map: the edge named by from_runtime, to_runtime and mechanism, which has to be on the map now, with an optional one-line reason of at most 400 UTF-8 bytes. The withdrawal is a new row and the earlier rows are kept; recording the edge again puts it back. Returns a receipt. |
| `get_runtime_boundaries` | Read the runtime boundary map: the effective crossing for each (from_runtime, to_runtime, mechanism) as {id, from_runtime, from_language, to_runtime, mechanism, notes, origin (recorded or imported), ref_sha, session_id, recorded_at, evidence_ids}, ordered by edge, and how many edges were withdrawn. An imported crossing carries no evidence. Every row is authored by a model and is served whole; model_calls is 0. It needs no session and writes nothing. |
| `record_territory_disposition` | Record whether a territory of concern-territories.md applies to the project, by its id (T1, T2, …): disposition 'applies' or 'disqualified'. A disqualified territory names the condition that rules it out, one paragraph of at most 400 UTF-8 bytes, and may point at the open question that records the doubt. The record is append-only: the newest row per territory is the effective one, and a correction is a new row. Returns a receipt. |

### `refresh` (8)

| Tool | Description |
|---|---|
| `plan_refresh_run` | Create an immutable unattended-refresh execution manifest. Pins commit range, source/provider/model/runtime inputs, determinism route, budgets, replicate identity, authority, side-effect envelope, child IDs, and output. Out-of-envelope providers or effects create a durable blocked plan before any dispatch. |
| `execute_refresh_run` | Advance a planned refresh idempotently through impact prediction/application, revalidation planning, bounded automatic dispatch, durable reconciliation, clean publication read-back, and completion. simulation_crash_after is a validation fault injector; deterministic child identities let resume adopt landed work. |
| `resume_refresh_run` | Resume an interrupted refresh by adopting deterministic child runs and attempts, then advancing from durable state. No worker success message is treated as completion. |
| `cancel_refresh_run` | Cancel a nonterminal refresh. Dispatched attempts are retained as failed history, their unfinished obligations return to ready, and no claim or obligation is marked resolved. |
| `land_refresh_result` | Land one provider result through the refresh envelope. A3 records budget/source/authority violations; this wrapper updates the refresh outbox but does not score or complete the run. |
| `fail_refresh_result` | Record a failed or timed-out refresh attempt without losing retry identity. Resume may dispatch the next deterministic attempt while policy permits. |
| `score_refresh_result` | Score a landed refresh result through the evidence-gated A3 closure contract. Completion still requires resume to reconcile all landed state and pass final projection read-back. |
| `get_refresh_run` | Read the immutable refresh manifest, custody events, provider outbox attempts, child-run state, blockers, durable projection proof, and completion basis. |

### `research` (7)

| Tool | Description |
|---|---|
| `propose_research_request` | Record and mechanically admit, defer, or reject a bounded external-research question. Admission requires a real decision field, anchored current evidence, an exhausted local search, named source classes and disconfirmers, expected information value of at least 9, and duplicate reconciliation. Rejections and deferrals remain durable and nonblocking by default. |
| `dispatch_research_request` | Dispatch only an admitted request as a complete Scholiast handoff. The workspace must already be a real, non-temporary scholiast/<slug> directory; the packet preserves the destination, local evidence, ruled-out ground, source ladder, disconfirmers, budget, output shape, and access-status rule. |
| `land_research_result` | Land a Scholiast result only with readable durable artifacts, append-only source provenance, per-source access status and limitations, calibrated external claims, and explicit contradictions to current repository observations. External claims are structurally separate from code claims. |
| `consume_research_result` | Reconcile one landed result to a named hypothesis, option, premise, or confidence reason, or record why it changed nothing. A changed effect must cite an external claim and exactly match its destination; this does not rewrite immutable decision or repository observations. |
| `expire_research_request` | Expire an admitted, deferred, dispatched, or landed request with a durable reason. Expiry is terminal and retained in queue metrics; rejected and consumed requests cannot be erased or relabeled. |
| `get_research_request` | Read one research request with its immutable contract, queue events, Scholiast handoff, landed source/claim provenance, preserved code contradictions, and consumption record. |
| `list_research_requests` | List the durable research queue, including rejected, deferred, admitted, dispatched, landed, consumed, and expired rows. Optional filters preserve visibility into backlog and research decision-yield denominators. |

### `resolution` (1)

| Tool | Description |
|---|---|
| `audit_resolution_invariants` | Audit authoritative resolution invariants across findings, temporal claims, contradictions, and revalidation obligations. Returns explicit violations; it never repairs or rewrites durable truth. |

### `revalidation` (7)

| Tool | Description |
|---|---|
| `plan_revalidation_run` | Create a bounded revalidation run from an applied impact run. The planner verifies one durable obligation per applied invalidation, compiles source-filtered evidence neighborhoods, and stores the exact work packets before dispatch. |
| `dispatch_revalidation_attempt` | Dispatch one immutable, uniquely identified attempt from a planned work packet. Enforces provider, concurrency, per-attempt, aggregate budget, retry-number, and maximum-attempt bounds before work begins. |
| `land_revalidation_result` | Record one worker result without discarding over-budget or out-of-authority telemetry. Duplicate or unknown deliveries become durable protocol violations and keep reconciliation red. |
| `fail_revalidation_attempt` | Record a failed or timed-out attempt, preserving it and reopening its obligation only when the configured retry budget remains. |
| `score_revalidation_result` | Score a landed result. Accepted work can close an obligation only with new structured evidence; revalidated outcomes additionally require a current replacement claim backed by that evidence. Rejected/inconclusive work retries or dead-letters by policy. |
| `reconcile_revalidation_run` | Reconcile expected obligations against attempts, landings, scores, closures, and protocol/budget/authority violations. Completion is exact fan-in, never non-emptiness; every diagnostic remains queryable. |
| `get_revalidation_dashboard` | Return revalidation summary counts plus queryable obligations, runs, attempts, and protocol violations. Filters keep blocked, retried, deferred, dead-letter, and orphaned work visible. |

### `review` (4)

| Tool | Description |
|---|---|
| `compile_review_brief` | Compile and persist a typed, token-bounded ReviewBrief from one durable change-impact run. Explicit impact relations select context first; every inclusion, declared drop, truncation, or block receives a reversible trace and every real gap receives an obligation destination. validation_ablate is a fault-injection control for A6 tests. |
| `publish_review_brief` | Publish a compiled ReviewBrief only after independently reconciling its immutable hash, every required section, the A2 impacted-seam denominator with nonempty provenance, and a perfect structural control score. |
| `get_review_brief` | Read a ReviewBrief with its typed sections, section-status and budget declarations, full retrieval trace, gap obligations, control components, and publication receipt. |
| `expand_review_brief_item` | Expand one included compact ReviewBrief item through its trace ID to the full typed source, evidence, impact provenance, and repository-validity checks at the reviewed commit. |

### `review-analysis` (9)

| Tool | Description |
|---|---|
| `plan_review_analysis` | Plan a sealed, observe-only A7 review analysis with at least two generator, refuter, and verifier passes. The manifest isolates same-context, varied-context, or heterogeneous-runtime conditions, pins provider and budget bounds, and accepts only published A6 briefs from one reviewed commit. |
| `dispatch_review_pass` | Dispatch one durable review outbox packet at its allowed stage. Generators receive one published ReviewBrief; refuters receive anonymous claim-plus-evidence packets; verifiers receive pooled evidence without prior verdicts. Structural leakage marks the run contaminated before provider work. |
| `land_review_pass` | Land one independent pass exactly once with usage, structured judgments, and repository-valid evidence inside the sealed source and budget envelope. Generator empty results require a non-vacuity report; refuter overturns require newly discovered disproving evidence. |
| `fail_review_pass` | Record a dispatched review pass failure and halt the analysis without manufacturing fan-in or retrying under the same pass identity. |
| `freeze_review_hypotheses` | After every generator lands, mechanically freeze candidate finding keys into anonymous challenge packets containing claim variants and structured evidence but no rationale, confidence, provider, model, or pass identity. |
| `aggregate_review_analysis` | Mechanically aggregate only after exact generator/refuter/verifier fan-in. Retain every disagreement and rationale; mark a hypothesis defeated only when a refuter's newly discovered evidence is independently reused by an overturning verifier. |
| `reveal_review_analysis_truth` | Reveal a blind fixture only after judgment is terminal, verify its salted seal, scan every dispatched packet for the content canary, and durably mark contaminated runs for exclusion. |
| `score_review_evaluation` | Score sealed clean, marker-only, treated, and null arms with at least two replicates per same-context, varied-context, and heterogeneous-runtime condition. Report each cell separately with set stability and metric step size; never pool, and exclude contaminated runs. |
| `get_review_analysis` | Read review-analysis manifest, pass custody, contamination, aggregation, and post-judgment reveal. Before aggregation it exposes pass status and hashes, never another pass's private runtime input or judgment payload. |

### `review-session` (7)

| Tool | Description |
|---|---|
| `compile_review_session` | Compile a compact decision surface from one reconciled composition run. It operationally distinguishes changed situation, active findings, survived/contested/defeated challenges, regressions, latent defects, stale knowledge, open obligations, unknowns, unverified suspicions, and ruled-out or fixed history. |
| `get_review_session` | Read the compact review situation, optionally one named section, plus advice-versus-decision completion custody, exports, and measured verification evaluations. Compact items expose stable record URIs and a one-call expansion pointer. |
| `expand_review_session_item` | Expand one compact review item directly to its durable source record and structured evidence, with a backlink to the parent review. This is the single progressive-disclosure hop for every actionable claim. |
| `complete_review_session` | Record which advice items were actually furnished and any user decisions separately. A decision can reference only furnished advice; absence of an accepted decision never becomes implicit acceptance. |
| `export_review_session` | Generate canonical JSON and Markdown under project storage from a furnished review session, with stable item identifiers, record links, expansion pointers, and an immutable publication hash. The export remains derived, never authoritative. |
| `verify_review_export` | Read the canonical export paths back and independently reconcile state, exact item coverage, and semantic content against the source review session. Label swaps, missing unknowns, path errors, and edited completion custody turn RED. |
| `record_review_session_evaluation` | Record decision-surface usability as verification minutes, missed constraints over an explicit denominator, and expansion count; satisfaction is optional context and cannot replace the task metrics. |

### `scope` (3)

| Tool | Description |
|---|---|
| `set_scope_rule` | Record one of the owner's survey-scope rules: exclude a path from the survey, or include one back from what the repository's ignore files or onboarding's meta sorting leave out. The pattern is an exact path, a directory prefix ending in / (design/ covers everything under it) or a glob (* within one segment, ** across segments). Call this only when the owner has asked, and quote the owner's own words that asked for it in owner_words; a rule without them is refused. The owner's rules win over gitignore and sorting; between two of them the more specific pattern decides, and the later one breaks a tie. A rule is withdrawn by a later rule that names it in supersedes. Returns the paths the rule now decides at the last reconciled revision (the count and up to 50 paths) and a reminder to run detect_changes, since a reconciliation recorded before the rule does not account for it. |
| `record_scope_sorting` | Record onboarding's sorting of a path, directory prefix or glob as product or meta. Product is code or material relevant to code (tests, fixtures, build, CI, configuration, documentation that ships or describes use), and the survey covers it. Meta is material about the project rather than part of it (plans, specs and reviews of past work, research, recorded evidence, notes), and the survey leaves it out. A meta row needs an inventory: at least one {file_path, line_range, excerpt} citation of a file under its pattern, checked against the last reconciled revision (HEAD before the first reconciliation) as add_evidence checks a citation. Inventory citations are kept apart from evidence: they never support a claim and no page prints them. They are accepted even when the path is already excluded. The most specific sorting row decides a path, and the later one breaks a tie; a row is withdrawn by a later row that names it in supersedes. In a legacy store, the first sorting row moves the store to sorted mode, where a survey path no sorting row covers counts as unsorted. Returns the paths the row now decides at the last reconciled revision and a reminder to run detect_changes. |
| `get_scope` | Read-only. The store's survey-scope mode (sorted, or legacy for a store surveyed before sorting existed), the active owner rules and sorting rows, the last reconciliation's recorded counts, and the survey set resolved under the active rows at revision (default: the last reconciled revision, else HEAD): its size, the excluded paths by source (gitignore, user, meta) and the unsorted paths (the count and up to 50). With path, names the owner rule, sorting row or gitignore match that decides that path, or says that nothing does. |

### `seams` (3)

| Tool | Description |
|---|---|
| `upsert_seam` | Record (or update) a seam — a boundary where two subsystems share an object (cache, queue, table, event bus, RPC interface, etc.). Per concern-seeding.md Territory 11, seams are mandatory Phase 2 output. Seam concerns (SC-N codes) can only be assessed once both parties reach 'mapped'; use get_seam_assessability to check readiness. |
| `list_seams` | List seams. Filter by a subsystem (returns seams where the subsystem is party_a or party_b). |
| `get_seam_assessability` | Return every seam with the status of both parties and whether it is currently assessable (both parties 'mapped'). Lets the adversarial agent triage which seam concerns can be evaluated now vs. which must wait. |

### `stale` (3)

| Tool | Description |
|---|---|
| `get_stale_backlog` | Return the scoped files that owe a re-reading, prioritized by their subsystem's access heat (hottest first). limit defaults to 10 and counts both kinds. owed says why: 'stale', the repository changed the file since the commit it was examined at (stale_reason 'git-drift' or 'absent'); 'unread', a 'candidate' row on a mapped subsystem, a file added after the pass that mapped it or missed by it. A mapped subsystem keeps its status either way: the status says a pass finished, and this backlog says what has drifted since. Read an unread file and classify it with update_file_classification, or defer it with its reason. Each row names the subsystem, the file and its ref_sha. Each row's evidence lists every evidence row citing the file with its anchor_state at anchors_at, the workspace HEAD: same-text, moved, changed (documentation edits included), gone (the file parsed and no definition has the symbol_id; renames are not followed), ambiguous (several definitions have it), unavailable (absence cannot be shown; reason says why) or unanchored (no anchor), with target_lines, the definition's lines there. It says what happened to the cited text, nothing more: same-text can still behave differently because something it calls or reads changed, so it is a place to look at the diff around, not a verdict. Nothing is cleared; clear_staleness clears a whole file. |
| `clear_staleness` | Mark a scoped file fresh after re-examination, setting its ref_sha to the commit it was reverified at (a name such as HEAD is resolved to its commit). Clearing is per file so re-reading one file does not silently vouch for the rest of its subsystem. Every clear records its basis in staleness_clears: evidence_id, an evidence row citing this file, or reason, one line of at most 400 bytes saying what the re-examination found; at least one is required. Returns the clear's id. |
| `retire_ledger_file` | Remove a file ledger row whose file no longer exists in the repository, or whose path the survey set excludes (a row detect_changes lists under excluded_with_rows), without discarding the subsystem's dispositions, findings, artifacts, or cross-references. Refuses while the file is still tracked and in the survey set, so this cannot be used to quietly narrow a subsystem's scope. Also refuses a subsystem's last row when its path is excluded: that row is what keeps the subsystem outside the survey, and it carries no obligation. |

### `storage-history` (2)

| Tool | Description |
|---|---|
| `commit_phase_gate` | Commit the current state of the storage directory with a label. Call at phase boundaries, end of onboarding, or any other moment that should be recoverable. Returns the short SHA and whether a commit actually happened (no-op if nothing changed since the last commit). The label is passed via stdin so special characters are never interpreted as args; labels must be single-line ≤500 chars. |
| `get_storage_history` | List recent commits on the storage directory. Useful for inspecting phase-gate history, auditing what changed across a session, or picking a rollback target. Returns short SHA, ISO date, and message for each commit, newest first. |

### `subsystems` (5)

| Tool | Description |
|---|---|
| `list_subsystems` | Return the registered subsystems (master plan), sorted by survey priority (1 = survey first), with unprioritized subsystems falling back to alphabetical. Optionally filter by status. Each row includes a finding rollup (confirmed_bugs) for quick dashboarding and the layer / priority the coordinator assigned. outside_survey is true for a subsystem whose ledger rows are all on paths the survey leaves out: it owes no survey work. |
| `upsert_subsystem` | Create or replace a subsystem entry. status defaults to 'unmapped' on create and to the current status on update. `priority` (integer, 1 = survey first) is optional — set it during onboarding Phase 5 so the master plan orders subsystems by survey urgency. Omit priority to leave it unchanged on update. Use update_subsystem_status to advance status without rewriting the other fields. |
| `update_subsystem_status` | Advance a subsystem's status along the survey progression (unmapped → scoping → structural → concerns → adversarial → mapped). Transitions are monotonic: the server rejects regressions so dependent dispositions and findings cannot be silently orphaned. Use reset_subsystem to explicitly discard prior survey data and restart from an earlier phase. The 'deferred' flag is orthogonal and can be set or cleared from any status. Returns the previous status. |
| `set_subsystem_priority` | Set a subsystem's survey priority (1 = survey first). Pass `priority: null` to clear. The coordinator assigns these during onboarding Phase 5 (ranking every identified subsystem by how much downstream work depends on it) and may refine them later when new dependencies are discovered or a human answers a `priority-ranking` open question. |
| `reset_subsystem` | Discard a subsystem's survey and reset its status to an earlier phase, or re-run the phase it stands at; it never climbs (a parked subsystem stands at the depth it was parked from). This is the only path that regresses a subsystem's knowledge depth — the normal update_subsystem_status tool rejects regressions. reset_subsystem deletes dependent rows (dispositions, findings, field-notes, xrefs) so the conspectus remains internally consistent with the new status. Explanations, narratives and imported survey bodies are append-only: instead of deleting them it appends a withdrawn row, with the reason as its body, for each slot, narrative or body that stands (this needs an active session), so the resurveyed subsystem owes a new explanation and a new structure narrative. The reason is recorded for audit; supply enough context that a future analyst understands why the earlier survey was discarded. |

### `vocabulary` (4)

| Tool | Description |
|---|---|
| `define_term` | Record a domain-vocabulary term used in this codebase. gloss is a one-sentence compressed definition (enough to use the term); expansion is the full explanation (enough to teach it). subsystem_id scopes a term; omit for codebase-wide terms, which discharge no subsystem's structural obligation. first_seen is a file:symbol@sha anchor whose revision must resolve and whose path must exist in that revision's tree; a term recorded without one is stored and anchors nothing. |
| `decline_domain_vocabulary` | Declare that a subsystem carries no domain vocabulary of its own, with the reason it does not. This is the other way to discharge the structural phase's vocabulary obligation: one term is enough, there is no quota, and 'none' is a real and common answer that has to be said out loud rather than left as silence. The record is append-only and is kept when a later pass does find a term. Refused for a subsystem that already has an anchored term. |
| `lookup_term` | Return a vocabulary entry (or null). Used by the notes agent to answer 'what does X mean here?' |
| `list_vocabulary` | List vocabulary. If subsystem_id is given, returns codebase-wide terms AND terms scoped to that subsystem (the set an agent operating inside a subsystem should know). Otherwise returns everything. |

### `xrefs` (2)

| Tool | Description |
|---|---|
| `add_xref` | Record a cross-reference between two subsystems. context is required and must carry at least one whitespace-delimited citation token of the form file:symbol@sha, with a 7-40 character hex revision — the token's path is validated as a workspace source path and its revision must resolve in the bound workspace. The surrounding prose is stored verbatim and the validated tokens come back in citations[]. The symbol is not checked for reachability: deciding whether a symbol exists at a revision needs a language parser this server does not have, so a citation records where the edge was read, not a symbol the server confirmed. relationship is free-form but should use one of the canonical values: shared-pattern, data-flow, dependency, mirrors, contention, temporal-coupling; an edge recorded because it crosses a subsystem boundary is data-flow or dependency. strength ∈ {observed, confirmed, structural}; defaults to 'observed'. |
| `get_xrefs` | Return cross-references involving a subsystem (as either source or target). |

<!-- TOOL-INVENTORY-END -->

See `../dev/specs/amanuensis-mcp-spec.md` for the tool surface and design
decisions (note: some areas have evolved past the spec — seams, artifacts,
evidence, and diagnosticity matrices are now first-class schema tables
rather than the markdown-only surface the spec describes).

## Install

```bash
cd mcp-server
npm install
npm run build
```

## Run

The server speaks standard MCP over stdio and can be launched by any local MCP
host:

```bash
node dist/index.js --workspace /path/to/your/codebase
```

An explicit workspace is optional. The server checks, in order,
`--workspace`, `AMANUENSIS_WORKSPACE`, Claude Code's
`CLAUDE_PROJECT_DIR` (resolved to the Git root containing it), the Git root
containing its process cwd, and finally the cwd itself. Under a user-level
registration (`AMANUENSIS_ACTIVATION_CONTRACT` of `codex-user-cwd-v1` or
`user-cwd-v1`), a directory outside any repository leaves the server unbound
until the workspace handshake instead.

Use the installer for client discovery. `amanuensis install` writes a
user-level registration and skill for every host it finds (Codex, Claude Code,
Copilot); `init` writes one project's adapter:

```bash
amanuensis install
amanuensis init --client claude
amanuensis init --client codex --scope project
amanuensis init --client vscode
amanuensis init --client generic
```

Each host uses a different configuration format; the installer emits only the
selected adapters. The portable units are the
stdio protocol and the `SKILL.md` workflow, not a universal config filename.

### MCP compatibility posture

The server currently follows the local-tool shape expected by the MCP
ecosystem:

- official SDK and stdio transport;
- JSON Schema inputs validated before handler logic;
- server-level initialization instructions for clients that do not load the
  Agent Skill;
- protocol-level `isError` plus backward-compatible text for failed tool
  results;
- `structuredContent` alongside serialized JSON for object-shaped results;
  array-shaped compatibility results remain text-only until output schemas are
  introduced; and
- conservative read-only, destructive, idempotent, and open-world annotations
  on every advertised tool.

The remaining portability limits are explicit. The full method requires an
Agent Skills-capable host or equivalent instructions. The 195-tool surface is
large for hosts without tool search or filtering. Tools do not yet advertise
per-tool output schemas, and list results are not uniformly paginated. The
server is local stdio only; a shared or hosted service would require
Streamable HTTP, authentication, and tenant isolation rather than exposing this
single-user process directly.

## Smoke test

`node test-smoke.mjs` exercises every tool against a fresh temp DB without
MCP transport. Useful for catching schema drift.

## Structure

```
src/
  index.ts           stdio transport + tool registry
  db.ts              schema load + idempotent init
  project.ts         project-key resolution, storage-dir git init
  session.ts         session table (server-owned)
  storage-git.ts     git operations over the storage directory
  helpers.ts         argument validators, result helpers
  schema.sql         canonical conspectus schema (embedded at install)
  tools/             30 tool groups — see auto-generated inventory above
```
