# Refresh (discharge drift, don't just measure it)

When the human says "refresh", "refresh the survey", "refresh the
conspectus", or "bring the conspectus up to date", run this loop.

The audit sweep produces a worklist. **This route works it.** The
difference matters: a conspectus that reports its drift accurately and
never retires any of it is a more honest version of the same problem —
the reader still cannot rely on what it says about unreviewed files.

You read source code here. That is the whole point.

## Status is history; currency is owed

A subsystem's status says what pass finished, and at which revision.
`mapped` means a complete pass finished at the revision of its latest
transition to `mapped`, and the pages print it that way: *Mapped at
a01d566 · 16 of 34 files unread, 3 stale*. It does not say the reading
is current. Currency is a separate axis, and it drifts in two ways:

- **stale**: a file the pass read has changed since.
- **unread**: a `candidate` row on a mapped subsystem. The file was added
  after the pass, or the pass missed it and a later scoping ledgered it.
  The advance to `mapped` refuses such a row (*"still 'candidate', never
  examined"*); once the subsystem is mapped, the server reports it instead.

New and missed files are a fact of life. The server refuses nothing for
either kind of drift and never demotes a subsystem for it; it reports
both, in `get_stale_backlog` and in `get_dashboard().unread_on_mapped`.
They are this route's work. Do not move a mapped subsystem back down the
ladder, or re-run its phases, because a file arrived.

## The cardinal rule

`clear_staleness` asserts **"I re-examined this file at this commit."**
It is a claim, not a counter reset.

Never clear a row you have not read. Never clear in bulk. If you find
yourself about to clear more rows than you have read excerpts from this
session, stop — you are about to write the single failure the
methodology exists to prevent, in the one record whose job is to say
what has actually been looked at.

Reading a file and finding it unchanged in substance is a legitimate
re-examination. Skipping it is not.

## Loop

### 1. Reconcile

```
detect_changes(current_sha=<HEAD>)
```

Read every part of the result, not just `stale_count`:

- `unledgered_paths` — tracked files no subsystem has classified. Assign
  them with `add_files_to_scope` before anything else; coverage claims
  made over an incomplete ledger are worthless.
  A path assigned to a mapped subsystem lands `candidate`, and the
  backlog then owes it as `unread`. To restate rows already in the
  ledger, leave `classification` out: the row keeps its classification
  and its `ref_sha`. A classification you pass is recorded as a reading
  at `ref_sha`.
- `absent_ledger_paths` — rows whose file the repository no longer
  tracks. Retire each with `retire_ledger_file`. This does not touch the
  subsystem's dispositions, findings, artifacts, or cross-references.
- `reconciled_tracked_paths` / `reconciled_ledger_rows` — the
  denominators. Report them alongside any zero.
- `unverifiable_ref_rows` — rows whose examination commit is no longer
  reachable. These need re-examination and a clear at a reachable
  commit; they cannot be verified in place. The status ladder says the
  same thing back: *"an unreachable anchor cannot be verified in
  place"*.
- `scope.unsorted_paths` — survey paths that no sorting row covers. A new
  path under a meta prefix inherits that prefix's category, so it is left out
  of the survey set and needs nothing. A new path under no rule is unsorted:
  sort it with `record_scope_sorting`, as `product` or as meta (a meta row
  needs an inventory of the files opened), and run `detect_changes` again before publication. Paths the
  survey set leaves out are not `unledgered_paths`, and no ledger row is owed
  for them.

`detect_changes` writes a reconciliation record, and two operations now
read it rather than take your word. Advancing a subsystem to `mapped`
and calling `materialize_docs` are both refused while *"the store has
not been reconciled against the repository at"* the revision being
published. Assigning the unledgered list before anything else is not
advice any more: publication is refused while the standing
reconciliation reports *"tracked path(s) with no ledger row"* or rows
the tree no longer carries. Every tracked path needs exactly one
subsystem assignment or an explicit exclusion with a reason before
coverage over that tree is published.

### 2. Order the work

```
get_stale_backlog(limit=<n>)
```

Ranked by access heat, so the files people actually read come first.
Rows exempt from obligation — `generated-ignore`, `vendor-ignore`,
`irrelevant` — never appear here and are not work. Their drift is
reported separately as `stale_exempt` and should be left alone.

Each row's `owed` says why it is here: `stale`, `unread`, or both. The
limit counts both kinds, so raise it until the backlog is empty or the
batch is as large as you will read.

### 3. Re-examine each file, then decide

<!-- code-index:begin -->
Read the file's diff before you decide. `get_stale_backlog` adds `anchor_state`
to each evidence row on a stale file. For an anchored row it says whether the
cited definition is `same-text`, `moved`, `changed`, `gone`, `ambiguous` or
`unavailable` at HEAD; `unanchored` marks an evidence row with no anchor. Use
`anchor_state` to see which cited definitions moved or changed. It says what
happened to the cited text and nothing more: `same-text` is a place to look at
the diff around, not a verdict, because something the definition calls or reads
may have changed. `anchor_state` does not decide `clear_staleness`, which clears
the whole file. Account for every evidence row, claim and disposition on the
file, anchored or not, before `clear_staleness`.
<!-- code-index:end -->

Read the file at HEAD and compare it against what the conspectus already
claims about it. There are three outcomes, and only one of them is a
clear:

**Substantively unchanged** — formatting, comments, moved code, no
behavioral difference. Re-examination is complete.
`clear_staleness(subsystem_id, file_path, ref_sha=<HEAD>, reason="<what you
found, one line>")`, or `evidence_id=` an evidence row you recorded for the file.
Without one the server answers `clear_staleness refuses: a clear records its
basis`; the basis is kept in `staleness_clears`, so the clear can be audited.

**Changed, and the recorded claims still hold** — the file evolved but
the dispositions, findings, and seam contracts written against it remain
true. Clear it, and record a field note if the change narrowed or
widened something a later reader would want to know about.

**Changed in a way that touches recorded claims** — a disposition cites a
symbol that no longer behaves as described, a finding's root cause was
refactored away, a seam contract moved. Do **not** simply clear. Attach
fresh evidence at HEAD and re-run the concern for that subsystem, or
record an open question naming what needs re-deciding. Then clear.

**An unread row** has no earlier reading to compare against. Read the
file at HEAD as Phase 2 would, then record it:
`update_file_classification(subsystem_id, file_path, classification="examined", ref_sha=<HEAD>)`,
or classify it `deferred-with-reason` and say why it was left unread.
If the file changes what the subsystem's records say, treat it as a
change that touches recorded claims, above. A row that owes both is read
once: clear its staleness with what you found, then classify it.

A file that invalidates a claim is the reason this loop exists. Treating
it as a flag to lower is how a conspectus rots while reporting itself
healthy.

**The subsystem's explanation.** A refresh that re-examines a subsystem whose
explanation cites changed files reads it with
`get_explanations(subject_type="subsystem", subject_id=<id>)`, whose
`evidence_ids` name what each slot cites, and revises or confirms it. To revise,
`record_explanation` at HEAD; *"an explanation cites the evidence it was written
from"*, so attach fresh evidence first. To confirm a body that still holds,
record the same text at HEAD, which is what moves the revision on the page. The
project account is read and revised the same way.

### 4. Checkpoint as you go

The backlog can be large. Work it in heat order, and
`commit_phase_gate` every batch with a label naming what was cleared.
Partial progress that is committed and honest beats a long run that
loses its work. Report how many rows were cleared, how many were
escalated to a concern re-pass, and how many remain.
Count unread rows the same way: how many were read, how many were
deferred, and how many remain.

### 5. Close

Re-run `detect_changes` to confirm the reconciliation still holds, then
`materialize_docs(clean_publish=true, verify_readback=true)` so the
published surface matches the state you just established. Check
`get_dashboard().staleness_measured` before repeating any freshness
claim in your summary.

## Reinitialization (a rebuild, not a refresh)

A reinitialization discards a conspectus and surveys again. The findings
the old one held do not go with it: they carry forward as unverified
obligations that this store has to decide.

- **`--carry-from` is required.** The rebuild driver refuses to start
  without it. An empty carry is a reasoned declaration, stated with
  `--carry-reason`; it is never expressed by leaving the argument off.
- **Three outcomes, each asserting something about this store.**
  `successor-finding` names a finding filed in this session;
  `ruled-out` requires evidence collected in this store and attached;
  `repaired` requires a commit that resolves and an attached reading
  taken at or after it. Overturning requires evidence, not vibes.
- **A fourth is written by the carry, not by hand.**
  `archived-terminal` records that the archive had already closed the
  finding. It is not one of the three authority-bearing outcomes and
  cannot be claimed as one.
- **The store is not fully surveyed while *"carried finding(s) have no
  terminal outcome"*.** A discarded defect is not a decided one.

## What finishing means

The route is finished when every obligation-bearing row has either been
cleared against a real re-examination or escalated into recorded work —
not when the count reaches zero. A remaining count with named reasons is
a healthy result. A zero you cannot account for is not.

An unread row on a mapped subsystem is finished when it is read and
classified, or deferred with its reason. The subsystem stays mapped
throughout.
