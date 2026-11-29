#!/usr/bin/env node
// Status is history; currency is a separate axis.
//
// "Mapped" says a complete pass finished at a revision, and requireExaminedScope
// refuses the advance while a row is unread. After that, a file that changes
// (stale) or one that is added or was missed (an unread 'candidate' row) is
// drift: reported and owed, never refused, and never a reason to demote the
// subsystem.
//
//   C1 — re-adding an examined row without a classification keeps it examined.
//   C2 — get_stale_backlog lists unread rows on mapped subsystems as owed work,
//        beside stale rows, and get_dashboard counts them.
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { openDatabase } from "./dist/db.js";
import { ensureProjectStorage, resolveProject } from "./dist/project.js";
import { dashboardTools } from "./dist/tools/dashboard.js";
import { fileTools } from "./dist/tools/files.js";
import { gitTools } from "./dist/tools/git.js";
import { staleTools } from "./dist/tools/stale.js";
import { subsystemTools } from "./dist/tools/subsystems.js";

const toolMap = new Map(
  [...fileTools, ...gitTools, ...staleTools, ...dashboardTools, ...subsystemTools].map((td) => [
    td.name,
    td,
  ]),
);
const call = (name, args, ctx) => toolMap.get(name).handler(args, ctx);

let passed = 0;
let failed = 0;
function t(label, fn) {
  try {
    fn();
    console.log(`  ok   ${label}`);
    passed++;
  } catch (e) {
    console.log(`  FAIL ${label}\n       ${e.message}`);
    failed++;
  }
}
function assert(cond, msg) {
  if (!cond) throw new Error(msg);
}

function git(ws, ...args) {
  const r = spawnSync("git", args, { cwd: ws, encoding: "utf8" });
  if (r.status !== 0) throw new Error(`git ${args.join(" ")}: ${r.stderr}`);
  return r.stdout.trim();
}

function writeAndCommit(ws, files, message) {
  for (const [path, body] of Object.entries(files)) {
    const full = join(ws, path);
    mkdirSync(dirname(full), { recursive: true });
    writeFileSync(full, body);
  }
  git(ws, "add", "-A");
  git(ws, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", message);
  return git(ws, "rev-parse", "HEAD");
}

function freshCtx() {
  const ws = mkdtempSync(join(tmpdir(), "currency-"));
  git(ws, "init", "-q");
  const project = resolveProject(ws);
  ensureProjectStorage(project, (databasePath) => openDatabase(databasePath).close());
  const db = openDatabase(project.dbPath);
  const ctx = { project, db, sessionId: "s-test" };
  db.prepare("INSERT INTO sessions (session_id, intent) VALUES ('s-test', 'currency')").run();
  return {
    ws,
    ctx,
    db,
    cleanup: () => {
      db.close();
      rmSync(ws, { recursive: true, force: true });
      rmSync(project.storagePath, { recursive: true, force: true });
    },
  };
}

const classificationOf = (db, sid, path) =>
  db
    .prepare("SELECT classification FROM file_ledger WHERE subsystem_id = ? AND file_path = ?")
    .get(sid, path)?.classification;

// ---------------------------------------------------------------- C1 ----

t("C1: re-adding an examined row without a classification keeps it examined", () => {
  const { ws, ctx, db, cleanup } = freshCtx();
  try {
    const base = writeAndCommit(ws, { "src/a.ts": "a\n", "src/b.ts": "b\n" }, "base");
    call("set_git_state", { canonical_branch: "main", onboarding_sha: base }, ctx);
    call("upsert_subsystem", { id: "B-01", name: "Core", status: "scoping" }, ctx);
    call(
      "add_files_to_scope",
      {
        subsystem_id: "B-01",
        ref_sha: base,
        files: [{ file_path: "src/a.ts", why_in_scope: "core", classification: "examined" }],
      },
      ctx,
    );
    // Phase 1 re-adds a batch with rationale only; a new file rides along.
    call(
      "add_files_to_scope",
      {
        subsystem_id: "B-01",
        ref_sha: base,
        files: [
          { file_path: "src/a.ts", why_in_scope: "core, restated" },
          { file_path: "src/b.ts", why_in_scope: "new" },
        ],
      },
      ctx,
    );
    const a = classificationOf(db, "B-01", "src/a.ts");
    assert(a === "examined", `the examined row was reset to ${a}`);
    const b = classificationOf(db, "B-01", "src/b.ts");
    assert(b === "candidate", `a new row without a classification is ${b}, not candidate`);
    const why = db
      .prepare("SELECT why_in_scope FROM file_ledger WHERE file_path = 'src/a.ts'")
      .get().why_in_scope;
    assert(why === "core, restated", `the rationale was not updated: ${why}`);
    // Nor does it vouch for the file at a later commit nobody read it at.
    const head = writeAndCommit(ws, { "src/a.ts": "a2\n" }, "edit");
    call(
      "add_files_to_scope",
      { subsystem_id: "B-01", ref_sha: head, files: [{ file_path: "src/a.ts" }] },
      ctx,
    );
    const ref = db.prepare("SELECT ref_sha FROM file_ledger WHERE file_path = 'src/a.ts'").get()
      .ref_sha;
    assert(ref === base, `the examined row moved to ${ref.slice(0, 8)} without a reading`);
    // An explicit classification still moves an existing row.
    call(
      "add_files_to_scope",
      {
        subsystem_id: "B-01",
        ref_sha: base,
        files: [{ file_path: "src/a.ts", classification: "candidate" }],
      },
      ctx,
    );
    const again = classificationOf(db, "B-01", "src/a.ts");
    assert(again === "candidate", `an explicit classification was ignored: ${again}`);
  } finally {
    cleanup();
  }
});

// ---------------------------------------------------------------- C2 ----

/**
 * B-01 mapped with one examined, one unread and one stale-and-examined file;
 * B-02 still at 'structural' with an unread file, which is progress and not drift.
 */
function mappedWithDrift() {
  const env = freshCtx();
  const { ws, ctx, db } = env;
  const base = writeAndCommit(
    ws,
    {
      "src/a.ts": "a\n",
      "src/b.ts": "b\n",
      "src/c.ts": "c\n",
      "src/gen.ts": "g\n",
      "lib/x.ts": "x\n",
    },
    "base",
  );
  call("set_git_state", { canonical_branch: "main", onboarding_sha: base }, ctx);
  call("upsert_subsystem", { id: "B-01", name: "Core", status: "scoping" }, ctx);
  call("upsert_subsystem", { id: "B-02", name: "Lib", status: "scoping" }, ctx);
  call(
    "add_files_to_scope",
    {
      subsystem_id: "B-01",
      ref_sha: base,
      files: [
        { file_path: "src/a.ts", classification: "examined" },
        { file_path: "src/b.ts", classification: "examined" },
        { file_path: "src/gen.ts", classification: "generated-ignore" },
      ],
    },
    ctx,
  );
  call(
    "add_files_to_scope",
    { subsystem_id: "B-02", ref_sha: base, files: [{ file_path: "lib/x.ts" }] },
    ctx,
  );
  // The mapping itself is not under test; the guard that gates it has its own.
  db.prepare("UPDATE subsystems SET status = 'mapped' WHERE id = 'B-01'").run();
  db.prepare("UPDATE subsystems SET status = 'structural' WHERE id = 'B-02'").run();
  // After the pass: a file is added and B-01's ledger takes it unread; another drifts.
  const head = writeAndCommit(ws, { "src/c.ts": "c2\n", "src/b.ts": "b2\n" }, "drift");
  call(
    "add_files_to_scope",
    { subsystem_id: "B-01", ref_sha: head, files: [{ file_path: "src/c.ts" }] },
    ctx,
  );
  call("detect_changes", { current_sha: head }, ctx);
  return env;
}

t("C2: the backlog lists unread files on a mapped subsystem beside stale ones", () => {
  const { ctx, db, cleanup } = mappedWithDrift();
  try {
    const backlog = call("get_stale_backlog", { limit: 50 }, ctx);
    const owed = backlog.map((r) => `${r.subsystem_id}:${r.source_path}:${r.owed.join("+")}`);
    const want = ["B-01:src/b.ts:stale", "B-01:src/c.ts:unread"];
    assert(
      JSON.stringify([...owed].sort()) === JSON.stringify(want),
      `backlog owes ${JSON.stringify(owed)}, not ${JSON.stringify(want)}`,
    );
    const unread = backlog.find((r) => r.source_path === "src/c.ts");
    assert(unread.classification === "candidate", `unread row reads ${unread.classification}`);
    assert(unread.stale_reason === null, `unread row carries stale_reason ${unread.stale_reason}`);
    // Drift is reported, not punished: the subsystem keeps its status.
    const status = db.prepare("SELECT status FROM subsystems WHERE id = 'B-01'").get().status;
    assert(status === "mapped", `B-01 was demoted to ${status}`);
  } finally {
    cleanup();
  }
});

t("C2: an unread file that is also stale is listed once, owing both", () => {
  const { ws, ctx, cleanup } = mappedWithDrift();
  try {
    const head = writeAndCommit(ws, { "src/c.ts": "c3\n" }, "more drift");
    call("detect_changes", { current_sha: head }, ctx);
    const rows = call("get_stale_backlog", { limit: 50 }, ctx).filter(
      (r) => r.source_path === "src/c.ts",
    );
    assert(rows.length === 1, `src/c.ts is listed ${rows.length} times`);
    assert(
      JSON.stringify(rows[0].owed) === JSON.stringify(["stale", "unread"]),
      `src/c.ts owes ${JSON.stringify(rows[0].owed)}`,
    );
    const dash = call("get_dashboard", {}, ctx);
    assert(dash.unread_on_mapped === 1, `dashboard counts ${dash.unread_on_mapped} unread on mapped`);
  } finally {
    cleanup();
  }
});

t("C2: the dashboard counts unread files on mapped subsystems, not elsewhere", () => {
  const { ctx, cleanup } = mappedWithDrift();
  try {
    const dash = call("get_dashboard", {}, ctx);
    assert(
      dash.unread_on_mapped === 1,
      `dashboard counts ${dash.unread_on_mapped} unread on mapped, not 1`,
    );
    // The structural subsystem's unread file is still counted where it always was.
    assert(dash.unexamined_files === 2, `unexamined_files is ${dash.unexamined_files}, not 2`);
  } finally {
    cleanup();
  }
});

t("C2: a stale row whose subsystem id has no subsystems row is still owed", () => {
  const { ws, ctx, cleanup } = freshCtx();
  try {
    const base = writeAndCommit(ws, { "src/a.ts": "a\n" }, "base");
    call("set_git_state", { canonical_branch: "main", onboarding_sha: base }, ctx);
    // add_files_to_scope accepts an id no upsert_subsystem registered.
    call(
      "add_files_to_scope",
      {
        subsystem_id: "Z-09",
        ref_sha: base,
        files: [{ file_path: "src/a.ts", classification: "examined" }],
      },
      ctx,
    );
    const head = writeAndCommit(ws, { "src/a.ts": "a2\n" }, "drift");
    call("detect_changes", { current_sha: head }, ctx);
    const backlog = call("get_stale_backlog", {}, ctx);
    assert(
      backlog.some((r) => r.subsystem_id === "Z-09" && r.owed.join() === "stale"),
      `the stale row is missing: ${JSON.stringify(backlog)}`,
    );
  } finally {
    cleanup();
  }
});

t("C2: the limit still applies across both kinds of owed work", () => {
  const { ctx, cleanup } = mappedWithDrift();
  try {
    const backlog = call("get_stale_backlog", { limit: 1 }, ctx);
    assert(backlog.length === 1, `limit 1 returned ${backlog.length} rows`);
  } finally {
    cleanup();
  }
});

console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed === 0 ? 0 : 1);
