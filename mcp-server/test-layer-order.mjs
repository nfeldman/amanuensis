#!/usr/bin/env node
// GATE LO1 — the layer order is a recorded judgment.
//
// The published layer map draws one row per layer. The order of the rows is
// the survey's judgment about the codebase, recorded with `record_layer_order`
// after weighing the orderings it could take; the materializer prints it and
// falls back to an order computed from the seams when none is recorded.
//
// Turns red when:
//   - `record_layer_order` or `get_layer_order` is not served;
//   - a valid order is refused, or does not read back as recorded, newest first;
//   - an order is accepted without an active session, with a principle that is
//     not one line, a reason that is not one paragraph, nothing considered, a
//     layer missing, unknown or repeated, a layer name or tile label over its
//     cap, a label for an unknown subsystem or a subsystem labelled twice, or a
//     revision that does not resolve — or a refusal leaves a row;
//   - a refusal does not open with `record_layer_order refuses:`;
//   - an UPDATE or DELETE on `layer_orders` succeeds;
//   - `get_layer_order` does not report a layer a subsystem took up after the
//     order was recorded, or reports an order when none is recorded.
//
// Prints exactly one last line: `GATE LO1 GREEN` (exit 0) or
// `GATE LO1 RED: <reason>` (exit 1). Reads no real store.

import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { ensureBuilt } from "./scripts/ensure-built.mjs";

const here = dirname(fileURLToPath(import.meta.url));
const failures = [];
let checked = 0;
function check(label, fn) {
  checked++;
  try {
    const detail = fn();
    if (detail) failures.push(`${label}: ${detail}`);
  } catch (error) {
    failures.push(`${label}: threw — ${String(error?.message ?? error).replace(/\s+/g, " ")}`);
  }
}
/** The refusal message `fn` throws, or null when it did not refuse. */
function refusal(fn) {
  try {
    fn();
    return null;
  } catch (error) {
    return String(error?.message ?? error);
  }
}
function git(cwd, ...args) {
  const result = spawnSync(
    "git",
    ["-c", "user.email=lo1@example.invalid", "-c", "user.name=lo1", "-c", "commit.gpgsign=false", ...args],
    { cwd, encoding: "utf8" },
  );
  return String(result.stdout ?? "").trim();
}

const RECORD = "record_layer_order";
const GET = "get_layer_order";

async function main() {
  const built = ensureBuilt();
  if (!built.ok) {
    checked++;
    failures.push(`L0 the server did not build: ${built.detail}`);
    return;
  }
  const { openDatabase } = await import("./dist/db.js");
  const { resolveProject, ensureProjectStorage } = await import("./dist/project.js");
  const records = await import("./dist/tools/project-records.js");
  const session = await import("./dist/tools/project.js");
  const tools = new Map([...records.projectRecordTools, ...session.projectTools].map((td) => [td.name, td]));
  const call = (name, args, ctx) => {
    const td = tools.get(name);
    if (!td) throw new Error(`no such tool: ${name}`);
    return td.handler(args, ctx);
  };

  check("L1 both tools are served", () =>
    [RECORD, GET].filter((name) => !tools.has(name)).join(", ") || null,
  );
  if (!tools.has(RECORD) || !tools.has(GET)) return;

  const scratch = mkdtempSync(join(tmpdir(), "amanuensis-lo1-"));
  const opened = [];
  function world(label, { active = true } = {}) {
    const ws = join(scratch, label);
    mkdirSync(join(ws, "src"), { recursive: true });
    git(ws, "init", "-q");
    writeFileSync(join(ws, "src", "a.ts"), "export const a = 1;\n");
    git(ws, "add", "-A");
    git(ws, "commit", "-q", "--no-verify", "-m", "seed");
    const project = resolveProject(ws, { selectionSource: "lo1-layer-order" });
    ensureProjectStorage(project, (path) => openDatabase(path).close());
    const ctx = { project, db: openDatabase(project.dbPath), sessionId: null };
    opened.push(ctx);
    const seed = ctx.db.prepare("INSERT INTO subsystems (id, name, status, layer) VALUES (?, ?, 'unmapped', ?)");
    seed.run("A-01", "Request handlers and the routing table", "api");
    seed.run("A-02", "Authentication", "api");
    seed.run("S-01", "Storage engine", "storage");
    seed.run("Q-01", "Query planner", "query");
    if (active) ctx.sessionId = call("start_session", { intent: `lo1-${label}` }, ctx).session_id;
    ctx.head = git(ws, "rev-parse", "HEAD");
    return ctx;
  }
  const count = (ctx) => ctx.db.prepare("SELECT COUNT(*) AS n FROM layer_orders").get().n;
  const valid = (ctx, over = {}) => ({
    principle: "request flow, from what a caller touches down to storage",
    reason: "A request enters at the handlers, is planned, and reaches the engine; a newcomer follows one request.",
    considered: [{ principle: "ownership", verdict: "The storage engine owns every shared object, so ownership and flow agree here." }],
    layers: [
      { layer: "api", name: "API" },
      { layer: "query", name: "Query" },
      { layer: "storage", name: "Storage" },
    ],
    labels: [{ subsystem_id: "A-01", label: "Handlers" }],
    ref_sha: ctx.head,
    ...over,
  });

  try {
    const empty = world("empty");
    check("L2 with no order recorded, get_layer_order says so and lists the layers now", () => {
      const got = call(GET, {}, empty);
      if (got.recorded !== false) return `recorded is ${got.recorded}`;
      return JSON.stringify(got.layers_now) === JSON.stringify(["api", "query", "storage"])
        ? null
        : `layers_now is ${JSON.stringify(got.layers_now)}`;
    });

    const w = world("valid");
    check("L3 a valid order is recorded and reads back as recorded", () => {
      const receipt = call(RECORD, valid(w), w);
      if (!receipt.ok) return `refused: ${receipt.error}`;
      const got = call(GET, {}, w);
      if (!got.recorded) return "get_layer_order reads no order";
      if (got.layers.map((l) => l.layer).join(",") !== "api,query,storage") return `layers ${JSON.stringify(got.layers)}`;
      if (got.labels[0]?.label !== "Handlers") return `labels ${JSON.stringify(got.labels)}`;
      if (got.considered.length !== 1) return `considered ${JSON.stringify(got.considered)}`;
      return got.subsystems_without_label.join(",") === "A-02,Q-01,S-01"
        ? null
        : `subsystems_without_label ${JSON.stringify(got.subsystems_without_label)}`;
    });
    check("L4 the newest row is the effective order, and the earlier one is kept", () => {
      call(RECORD, valid(w, { principle: "ownership", layers: [
        { layer: "query", name: "Query" },
        { layer: "api", name: "API" },
        { layer: "storage", name: "Storage" },
      ] }), w);
      const got = call(GET, {}, w);
      if (got.principle !== "ownership") return `principle ${got.principle}`;
      return count(w) === 2 ? null : `${count(w)} row(s)`;
    });
    check("L5 the table is append-only", () => {
      const update = refusal(() => w.db.prepare("UPDATE layer_orders SET principle = 'x'").run());
      const remove = refusal(() => w.db.prepare("DELETE FROM layer_orders").run());
      return update && remove ? null : "an UPDATE or DELETE succeeded";
    });
    check("L6 a layer taken up after the order was recorded is reported", () => {
      w.db.prepare("INSERT INTO subsystems (id, name, status, layer) VALUES ('O-01', 'Operations', 'unmapped', 'ops')").run();
      const got = call(GET, {}, w);
      return JSON.stringify(got.layers_not_ordered) === '["ops"]' ? null : `layers_not_ordered ${JSON.stringify(got.layers_not_ordered)}`;
    });

    const inactive = world("inactive", { active: false });
    check("L7 the writer needs an active session", () => {
      const said = refusal(() => call(RECORD, valid(inactive), inactive));
      if (!said?.startsWith(`${RECORD} requires an active session`)) return `said ${said}`;
      return count(inactive) === 0 ? null : "a row was written";
    });

    const r = world("refusals");
    const cases = [
      ["principle with a line break", { principle: "flow\nand more" }, "principle is one line"],
      ["blank reason", { reason: " " }, "reason is one paragraph"],
      ["reason over 400 bytes", { reason: "x".repeat(401) }, "reason is one paragraph"],
      ["nothing considered", { considered: [] }, "considered lists"],
      ["a considered entry with no verdict", { considered: [{ principle: "ownership" }] }, "considered lists"],
      ["a layer missing", { layers: [{ layer: "api", name: "API" }, { layer: "query", name: "Query" }] }, "Missing: storage"],
      ["an unknown layer", { layers: [...valid(r).layers, { layer: "ui", name: "UI" }] }, "No subsystem records: ui"],
      ["a layer twice", { layers: [...valid(r).layers, { layer: "api", name: "API again" }] }, "Named twice: api"],
      ["a layer name over 40", { layers: [{ layer: "api", name: "A".repeat(41) }, ...valid(r).layers.slice(1)] }, "the name for layer api"],
      ["a label over 24", { labels: [{ subsystem_id: "A-01", label: "L".repeat(25) }] }, "the label for A-01"],
      ["a subsystem labelled twice", { labels: [{ subsystem_id: "A-01", label: "One" }, { subsystem_id: "A-01", label: "Two" }] }, "the label for A-01"],
      ["a label for no subsystem", { labels: [{ subsystem_id: "Z-99", label: "Ghost" }] }, "no subsystem Z-99"],
      ["a revision that does not resolve", { ref_sha: "0000000000000000000000000000000000000000" }, "ref_sha"],
    ];
    for (const [label, over, words] of cases) {
      check(`L8 refuses ${label}`, () => {
        const said = refusal(() => call(RECORD, valid(r, over), r));
        if (said === null) return "accepted";
        if (!said.startsWith(`${RECORD} refuses:`)) return `the refusal does not open with the tool's name: ${said}`;
        return said.includes(words) ? null : `the refusal does not say "${words}": ${said}`;
      });
    }
    check("L9 no refusal left a row", () => (count(r) === 0 ? null : `${count(r)} row(s)`));
  } finally {
    for (const ctx of opened) {
      try {
        ctx.db.close();
      } catch {
        /* reported already */
      }
      rmSync(ctx.project.storagePath, { recursive: true, force: true });
    }
    rmSync(scratch, { recursive: true, force: true });
  }
}

try {
  await main();
} catch (error) {
  failures.push(`X1 the gate did not finish: ${String(error?.message ?? error).replace(/\s+/g, " ")}`);
}
console.log(`  ran  ${checked} assertion(s) against ${join(here, "dist")}`);
for (const failure of failures) console.log(`  FAIL ${failure}`);
console.log(failures.length ? `GATE LO1 RED: ${failures[0]}` : "GATE LO1 GREEN");
process.exit(failures.length ? 1 : 0);
