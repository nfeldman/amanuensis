Figures on the published pages, a stored layer order, and a subsystem status that stays history while drift is reported beside it.

### Changes

- **Survey figures.** The Overview leads with the codebase's purpose, four bars
  against their wholes (files read, findings, boundaries, decisions open), the open
  findings named most severe first, and a map of the parts in a disclosure that
  remembers being collapsed. Architecture opens with one layer map in place of the
  recorded-boundary drawing and seam topology, and draws the dependencies as a
  matrix or a layered graph, with a switch between them; the full lists of
  dependencies and runtime boundaries are folded under their drawings. Pointing at
  a box in the graph marks its arrows. The runtime boundary map draws each runtime
  once, with an arrow per boundary labelled by its mechanism; imported boundaries
  are dashed. Each Architecture section folds under its heading and stays folded
  on the reader's next visit. Boundaries gains a matrix of which
  subsystems share a boundary, Files a square per file the survey means to read, and
  Open findings a dot per finding. Every figure has a text list beside it.
- **Layer order.** `record_layer_order` stores the order the pages draw the layers in,
  the principle behind it, the orderings weighed, and short tile labels;
  `get_layer_order` reads it back. Without one the pages fall back to ownership order,
  where a layer sits below the layers that use what it owns, and say which order they
  used.
- **Status and currency.** `mapped` now reads as history: a complete pass finished at
  a revision. A file added or missed afterwards is listed as unread in
  `get_stale_backlog`, beside stale files, and counted as `unread_on_mapped` on the
  dashboard. No subsystem is demoted for it. The pages print "Mapped at" the revision
  with the unread and stale counts since, and Hot spots gains a Status column.
- **Fixes.** Re-adding an examined file with `add_files_to_scope` and no
  classification no longer resets it to unread or moves its revision.
  `get_stale_backlog` no longer drops rows ledgered under a subsystem id that was
  never registered. The npm package no longer ships the materializer's test fixtures
  and test scripts, which takes the packed tarball from 3.6 MB to 2.6 MB.

The store gains a `layer_orders` table. The normal server adds it when it opens a
store. A store last opened by an earlier release is refused by
`--consumer-read-only` until the normal server has opened it once.

### Validation scope

The repository's [`tests` workflow passed](https://github.com/nfeldman/amanuensis/actions/runs/47693809003) at the release commit, and the
publish workflow verified the packed artifact before it published.
[Publication succeeded](https://github.com/nfeldman/amanuensis/actions/runs/47695082789), and [all four Linux/macOS
Node.js 20/22 smoke jobs passed](https://github.com/nfeldman/amanuensis/actions/runs/47695969628) against the registry version.
Every server and materializer CI step also ran serially in a fresh clone of the release
commit, the materializer under Python 3.11. The project's own published pages were
rebuilt from its store with this release and read back green on state, coverage and
content.

Product efficacy remains unestablished.

Install this exact prerelease with:

```bash
npm install -g @gruetech/amanuensis@0.3.0-beta.3
amanuensis install
amanuensis status
```

If you installed an earlier release, run `amanuensis upgrade` instead of `install`,
then restart your agents so existing connections load the new server. Until
`1.0.0`, breaking changes remain possible between releases.
