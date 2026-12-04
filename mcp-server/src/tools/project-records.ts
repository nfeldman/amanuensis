import {
  ok,
  optString,
  requireEnum,
  requireString,
  requireSurveyScopeForEvidence,
  resolveWorkspaceCommit,
  type ServerContext,
  type ToolDefinition,
  ToolError,
} from "../helpers.js";
import { readRuntimeBoundaries, requireActiveSession } from "../invariants.js";
import { TERRITORY_DISPOSITIONS } from "../vocabulary.js";
import { isTerritoryId, TERRITORY_IDS } from "./concerns.js";
import {
  byteLength,
  EVIDENCE_CAP,
  isOneParagraph,
  LINE_BREAK,
  REASON_CAP,
} from "./explanations.js";

/** The project's name and each cell of the runtime boundary table are short, one-line labels. */
const LABEL_CAP = 120;
/** A boundary's notes sit in one table cell. */
const NOTES_CAP = 400;

/**
 * The refusal sentences, one table per tool. Each begins with its own tool's
 * name so `check-refusal-parity.mjs` reads it as that tool's refusal, and each
 * names the repair rather than only the fault.
 */
const PROFILE_REFUSALS = {
  name: () =>
    `record_project_profile refuses: a name is one line of at most ${LABEL_CAP} characters. Say what the project is called, as its repository or manifest does.`,
  revision: (ref: string) =>
    `record_project_profile refuses: ref_sha ${ref} does not resolve to a commit in the bound workspace. Record the revision the name was read at.`,
} as const;

const BOUNDARY_REFUSALS = {
  field: (field: string) =>
    `record_runtime_boundary refuses: ${field} is one line of at most ${LABEL_CAP} characters with no '|'. Shorten it; the map is a table with one row per crossing.`,
  notes: () =>
    `record_runtime_boundary refuses: notes is one line of at most ${NOTES_CAP} bytes with no '|'. Say less; the cap counts UTF-8 bytes.`,
  citesEvidence: () =>
    "record_runtime_boundary refuses: a crossing cites the evidence it was read from. Pass evidence_ids naming evidence rows that exist; add_evidence records one.",
  tooManyEvidence: () =>
    `record_runtime_boundary refuses: a crossing cites at most ${EVIDENCE_CAP} evidence rows. Cite the rows the crossing rests on.`,
  revision: (ref: string) =>
    `record_runtime_boundary refuses: ref_sha ${ref} does not resolve to a commit in the bound workspace. Record the revision the crossing was read at.`,
} as const;

const WITHDRAW_REFUSALS = {
  noEdge: (from: string, to: string, mechanism: string) =>
    `withdraw_runtime_boundary refuses: no crossing from ${from} to ${to} by ${mechanism} is on the map. Name an edge get_runtime_boundaries lists.`,
  reason: () =>
    `withdraw_runtime_boundary refuses: a reason is one line of at most ${NOTES_CAP} bytes with no '|'. Say why the crossing is gone in fewer.`,
  revision: (ref: string) =>
    `withdraw_runtime_boundary refuses: ref_sha ${ref} does not resolve to a commit in the bound workspace. Record the revision the crossing was found gone at.`,
} as const;

const TERRITORY_REFUSALS = {
  territory: () =>
    `record_territory_disposition refuses: territory is the id of a territory in concern-territories.md, ${TERRITORY_IDS[0]} to ${TERRITORY_IDS.at(-1)}, such as T7. Name it by id, not in words.`,
  needsCondition: () =>
    "record_territory_disposition refuses: a disqualified territory names the condition that rules it out. Pass condition, one paragraph.",
  condition: () =>
    `record_territory_disposition refuses: a condition is one paragraph of at most ${REASON_CAP} bytes, with no blank line and no line starting with '#', '-', '*' or '|'.`,
  noQuestion: (id: number) =>
    `record_territory_disposition refuses: no open question ${id}. Pass the id record_open_question returned, or omit it.`,
  revision: (ref: string) =>
    `record_territory_disposition refuses: ref_sha ${ref} does not resolve to a commit in the bound workspace. Record the revision the territory was judged at.`,
} as const;

/** A layer's display name heads a row of the layer map; a subsystem's label fits a tile. */
const LAYER_NAME_CAP = 40;
const TILE_LABEL_CAP = 24;
/** The orderings weighed and set aside: at least one, so the choice is a choice. */
const CONSIDERED_MIN = 1;
const CONSIDERED_MAX = 8;

const LAYER_ORDER_REFUSALS = {
  principle: () =>
    `record_layer_order refuses: principle is one line of at most ${LABEL_CAP} characters. Name the ordering, such as "request flow, from what a caller touches down to storage".`,
  reason: () =>
    `record_layer_order refuses: reason is one paragraph of at most ${REASON_CAP} bytes. Say why this ordering suits this codebase.`,
  considered: () =>
    `record_layer_order refuses: considered lists ${CONSIDERED_MIN} to ${CONSIDERED_MAX} other orderings, each {principle, verdict}: a principle of one line of at most ${LABEL_CAP} characters and a verdict of one line of at most ${NOTES_CAP} bytes saying why it was set aside.`,
  layers: (missing: string[], extra: string[], repeated: string[]) =>
    `record_layer_order refuses: layers names every layer the subsystems record, once each, top first.${missing.length ? ` Missing: ${missing.join(", ")}.` : ""}${extra.length ? ` No subsystem records: ${extra.join(", ")}.` : ""}${repeated.length ? ` Named twice: ${repeated.join(", ")}.` : ""} list_subsystems shows each subsystem's layer.`,
  layerName: (layer: string) =>
    `record_layer_order refuses: the name for layer ${layer} is one line of at most ${LAYER_NAME_CAP} characters. It heads a row of the layer map.`,
  label: (id: string) =>
    `record_layer_order refuses: the label for ${id} is one line of at most ${TILE_LABEL_CAP} characters and names a subsystem once. It is printed on the subsystem's tile; the full name stays on its page.`,
  unknownSubsystem: (id: string) =>
    `record_layer_order refuses: no subsystem ${id}. Label the subsystems list_subsystems shows.`,
  revision: (ref: string) =>
    `record_layer_order refuses: ref_sha ${ref} does not resolve to a commit in the bound workspace. Record the revision the order was judged at.`,
} as const;

/** One line of at most `cap` characters, trimmed, with no `|` when it sits in a table cell. */
function isOneLine(text: string, cap: number, cell: boolean): boolean {
  return (
    text !== "" &&
    [...text].length <= cap &&
    !LINE_BREAK.test(text) &&
    (!cell || !text.includes("|"))
  );
}

/** The revision, resolved in the bound workspace; a failure to resolve is this tool's refusal, in its own words. */
function resolveRevision(
  ctx: ServerContext,
  args: Record<string, unknown>,
  refusal: (ref: string) => string,
): string {
  const ref = requireString(args, "ref_sha");
  try {
    return resolveWorkspaceCommit(ctx, ref);
  } catch (error) {
    if (!(error instanceof ToolError)) throw error;
    throw new ToolError(refusal(ref));
  }
}

/** The text of an optional argument, trimmed, or null when absent or blank. */
function optTrimmed(args: Record<string, unknown>, key: string): string | null {
  const value = optString(args, key);
  const trimmed = value?.trim() ?? "";
  return trimmed === "" ? null : trimmed;
}

/** The evidence ids a crossing cites: at least one, all of them present. */
function boundaryEvidence(ctx: ServerContext, args: Record<string, unknown>): number[] {
  const supplied = args.evidence_ids;
  if (!Array.isArray(supplied) || !supplied.every((v) => Number.isInteger(v))) {
    throw new ToolError("expected integer[] for evidence_ids");
  }
  const ids = [...new Set(supplied as number[])];
  if (ids.length === 0) throw new ToolError(BOUNDARY_REFUSALS.citesEvidence());
  if (ids.length > EVIDENCE_CAP) throw new ToolError(BOUNDARY_REFUSALS.tooManyEvidence());
  const found = ctx.db
    .prepare(`SELECT COUNT(*) AS n FROM evidence WHERE id IN (${ids.map(() => "?").join(", ")})`)
    .get(...ids) as { n: number };
  if (found.n !== ids.length) throw new ToolError(BOUNDARY_REFUSALS.citesEvidence());
  requireSurveyScopeForEvidence(ctx, "record_runtime_boundary", "evidence_ids", ids);
  return ids;
}

/** An edge's three identifying labels, each one line with no `|`. */
function edgeLabels(args: Record<string, unknown>) {
  const labels = { from_runtime: "", to_runtime: "", mechanism: "" };
  for (const key of Object.keys(labels) as Array<keyof typeof labels>) {
    const text = requireString(args, key).trim();
    if (!isOneLine(text, LABEL_CAP, true)) throw new ToolError(BOUNDARY_REFUSALS.field(key));
    labels[key] = text;
  }
  return labels;
}

const EDGE_PROPERTIES = {
  from_runtime: { type: "string" },
  to_runtime: { type: "string" },
  mechanism: { type: "string" },
} as const;

/** An array argument's objects, each with the given string fields trimmed; anything else is a refusal. */
function objectList<K extends string>(
  args: Record<string, unknown>,
  key: string,
  fields: readonly K[],
  refusal: () => string,
): Array<Record<K, string>> {
  const supplied = args[key];
  if (supplied === undefined) return [];
  if (!Array.isArray(supplied)) throw new ToolError(refusal());
  return supplied.map((entry) => {
    if (entry === null || typeof entry !== "object" || Array.isArray(entry))
      throw new ToolError(refusal());
    const out = {} as Record<K, string>;
    for (const field of fields) {
      const value = (entry as Record<string, unknown>)[field];
      if (typeof value !== "string") throw new ToolError(refusal());
      out[field] = value.trim();
    }
    return out;
  });
}

/** The distinct layers the subsystems record now, as they spell them. */
function recordedLayers(ctx: ServerContext): string[] {
  return (
    ctx.db
      .prepare(
        "SELECT DISTINCT layer FROM subsystems WHERE layer IS NOT NULL AND trim(layer) <> '' ORDER BY layer",
      )
      .all() as Array<{ layer: string }>
  ).map((r) => r.layer);
}

interface LayerOrderRow {
  id: number;
  principle: string;
  reason: string;
  considered: string;
  layers: string;
  labels: string;
  ref_sha: string;
  session_id: string;
  recorded_at: string;
}

/** The effective layer order, parsed, and how it stands against the subsystems as they are now. */
function readLayerOrder(ctx: ServerContext) {
  const latest = ctx.db.prepare("SELECT * FROM layer_orders ORDER BY id DESC LIMIT 1").get() as
    | LayerOrderRow
    | undefined;
  if (!latest) return { recorded: false as const, layers_now: recordedLayers(ctx) };
  const layers = JSON.parse(latest.layers) as Array<{ layer: string; name: string }>;
  const labels = JSON.parse(latest.labels) as Array<{ subsystem_id: string; label: string }>;
  const now = recordedLayers(ctx);
  const named = new Set(layers.map((l) => l.layer));
  const ids = (
    ctx.db.prepare("SELECT id FROM subsystems ORDER BY id").all() as Array<{ id: string }>
  ).map((r) => r.id);
  const labelled = new Set(labels.map((l) => l.subsystem_id));
  return {
    recorded: true as const,
    id: latest.id,
    principle: latest.principle,
    reason: latest.reason,
    considered: JSON.parse(latest.considered) as Array<{ principle: string; verdict: string }>,
    layers,
    labels,
    ref_sha: latest.ref_sha,
    session_id: latest.session_id,
    recorded_at: latest.recorded_at,
    // A layer a subsystem took up after the order was recorded is not in it;
    // the pages place it after the recorded ones and say so.
    layers_not_ordered: now.filter((layer) => !named.has(layer)),
    layers_no_longer_recorded: layers.map((l) => l.layer).filter((layer) => !now.includes(layer)),
    subsystems_without_label: ids.filter((id) => !labelled.has(id)),
  };
}

export const projectRecordTools: ToolDefinition[] = [
  {
    name: "record_project_profile",
    description:
      "Record the project's name, bound to a revision: the replacement for the codebase line of the onboarding report. The name is one line of at most 120 characters. The record is append-only: the newest row is the effective name, and a correction is a new row. Returns a receipt.",
    inputSchema: {
      type: "object",
      properties: { name: { type: "string" }, ref_sha: { type: "string" } },
      required: ["name", "ref_sha"],
      additionalProperties: false,
    },
    handler: (args, ctx) => {
      const sessionId = requireActiveSession(ctx, "record_project_profile");
      const name = requireString(args, "name").trim();
      if (!isOneLine(name, LABEL_CAP, false)) throw new ToolError(PROFILE_REFUSALS.name());
      const refSha = resolveRevision(ctx, args, PROFILE_REFUSALS.revision);
      const result = ctx.db
        .prepare("INSERT INTO project_profile (name, ref_sha, session_id) VALUES (?, ?, ?)")
        .run(name, refSha, sessionId);
      return ok({ id: Number(result.lastInsertRowid), name, ref_sha: refSha });
    },
  },
  {
    name: "record_layer_order",
    description:
      "Record how the published pages lay the codebase out: the order of its layers, top first, and the principle that order follows. Weigh the orderings this codebase could take (request flow, ownership of what subsystems share, build or dependency order, lifecycle, or one the code suggests) before choosing. principle is one line of at most 120 characters naming the chosen ordering; reason is one paragraph of at most 400 bytes saying why it suits this codebase; considered lists 1 to 8 orderings set aside, each {principle, verdict}. layers names every layer the subsystems record, once each, top first, as {layer, name}: layer is spelled as the subsystems record it and name is a display name of at most 40 characters. labels is optional: {subsystem_id, label}, a tile label of at most 24 characters per subsystem; a subsystem with none prints its full name. The record is append-only: the newest row is effective, so a correction is a new row. Returns a receipt.",
    inputSchema: {
      type: "object",
      properties: {
        principle: { type: "string" },
        reason: { type: "string" },
        considered: {
          type: "array",
          items: {
            type: "object",
            properties: { principle: { type: "string" }, verdict: { type: "string" } },
            required: ["principle", "verdict"],
            additionalProperties: false,
          },
        },
        layers: {
          type: "array",
          items: {
            type: "object",
            properties: { layer: { type: "string" }, name: { type: "string" } },
            required: ["layer", "name"],
            additionalProperties: false,
          },
        },
        labels: {
          type: "array",
          items: {
            type: "object",
            properties: { subsystem_id: { type: "string" }, label: { type: "string" } },
            required: ["subsystem_id", "label"],
            additionalProperties: false,
          },
        },
        ref_sha: { type: "string" },
      },
      required: ["principle", "reason", "considered", "layers", "ref_sha"],
      additionalProperties: false,
    },
    handler: (args, ctx) => {
      const sessionId = requireActiveSession(ctx, "record_layer_order");
      const principle = requireString(args, "principle").trim();
      if (!isOneLine(principle, LABEL_CAP, false))
        throw new ToolError(LAYER_ORDER_REFUSALS.principle());
      const reason = requireString(args, "reason").trim();
      if (reason === "" || byteLength(reason) > REASON_CAP || !isOneParagraph(reason)) {
        throw new ToolError(LAYER_ORDER_REFUSALS.reason());
      }
      const considered = objectList(
        args,
        "considered",
        ["principle", "verdict"] as const,
        LAYER_ORDER_REFUSALS.considered,
      );
      if (
        considered.length < CONSIDERED_MIN ||
        considered.length > CONSIDERED_MAX ||
        !considered.every(
          (c) =>
            isOneLine(c.principle, LABEL_CAP, false) &&
            byteLength(c.verdict) <= NOTES_CAP &&
            isOneLine(c.verdict, NOTES_CAP, false),
        )
      ) {
        throw new ToolError(LAYER_ORDER_REFUSALS.considered());
      }
      const layers = objectList(args, "layers", ["layer", "name"] as const, () =>
        LAYER_ORDER_REFUSALS.layers([], [], []),
      );
      const now = recordedLayers(ctx);
      const seen = new Set<string>();
      const repeated: string[] = [];
      for (const { layer } of layers) {
        if (seen.has(layer)) repeated.push(layer);
        seen.add(layer);
      }
      const missing = now.filter((layer) => !seen.has(layer));
      const extra = [...seen].filter((layer) => !now.includes(layer));
      if (missing.length || extra.length || repeated.length || layers.length === 0) {
        throw new ToolError(LAYER_ORDER_REFUSALS.layers(missing, extra, repeated));
      }
      for (const { layer, name } of layers) {
        if (!isOneLine(name, LAYER_NAME_CAP, false))
          throw new ToolError(LAYER_ORDER_REFUSALS.layerName(layer));
      }
      const labels = objectList(args, "labels", ["subsystem_id", "label"] as const, () =>
        LAYER_ORDER_REFUSALS.label("each entry"),
      );
      const known = new Set(
        (ctx.db.prepare("SELECT id FROM subsystems").all() as Array<{ id: string }>).map(
          (r) => r.id,
        ),
      );
      const labelled = new Set<string>();
      for (const { subsystem_id: id, label } of labels) {
        if (!known.has(id)) throw new ToolError(LAYER_ORDER_REFUSALS.unknownSubsystem(id));
        if (labelled.has(id) || !isOneLine(label, TILE_LABEL_CAP, false)) {
          throw new ToolError(LAYER_ORDER_REFUSALS.label(id));
        }
        labelled.add(id);
      }
      const refSha = resolveRevision(ctx, args, LAYER_ORDER_REFUSALS.revision);
      const result = ctx.db
        .prepare(
          `INSERT INTO layer_orders (principle, reason, considered, layers, labels, ref_sha, session_id)
           VALUES (?, ?, ?, ?, ?, ?, ?)`,
        )
        .run(
          principle,
          reason,
          JSON.stringify(considered),
          JSON.stringify(layers),
          JSON.stringify(labels),
          refSha,
          sessionId,
        );
      return ok({
        id: Number(result.lastInsertRowid),
        principle,
        layers: layers.map((l) => l.layer),
        labels: labels.length,
        ref_sha: refSha,
      });
    },
  },
  {
    name: "get_layer_order",
    description:
      "Read the effective layer order: {recorded, id, principle, reason, considered, layers (top first, each {layer, name}), labels ({subsystem_id, label}), ref_sha, session_id, recorded_at}, and how it stands against the subsystems now: layers_not_ordered (layers a subsystem records that the order does not name), layers_no_longer_recorded, and subsystems_without_label. With none recorded, {recorded: false, layers_now}. Every field is authored by a model and is served whole; model_calls is 0. It needs no session and writes nothing.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    handler: (_args, ctx) => ok({ ...readLayerOrder(ctx), model_calls: 0 }),
  },
  {
    name: "record_runtime_boundary",
    description:
      "Record one crossing between runtimes on the runtime boundary map: from_runtime (with its from_language), to_runtime and the mechanism of the crossing, with notes and the evidence it was read from. Each of from_runtime, from_language, to_runtime and mechanism is one line of at most 120 characters with no '|'; notes is one line of at most 400 UTF-8 bytes. At least one evidence row is required and at most 64 may be cited. The record is append-only: the newest row per (from_runtime, to_runtime, mechanism) is the effective one, so a correction is a new row, and withdraw_runtime_boundary removes an edge. Returns a receipt.",
    inputSchema: {
      type: "object",
      properties: {
        ...EDGE_PROPERTIES,
        from_language: { type: "string" },
        notes: { type: "string" },
        evidence_ids: { type: "array", items: { type: "integer" } },
        ref_sha: { type: "string" },
      },
      required: ["from_runtime", "to_runtime", "mechanism", "evidence_ids", "ref_sha"],
      additionalProperties: false,
    },
    handler: (args, ctx) => {
      const sessionId = requireActiveSession(ctx, "record_runtime_boundary");
      const edge = edgeLabels(args);
      const fromLanguage = optTrimmed(args, "from_language");
      if (fromLanguage !== null && !isOneLine(fromLanguage, LABEL_CAP, true)) {
        throw new ToolError(BOUNDARY_REFUSALS.field("from_language"));
      }
      const notes = optTrimmed(args, "notes");
      if (notes !== null && (byteLength(notes) > NOTES_CAP || !isOneLine(notes, NOTES_CAP, true))) {
        throw new ToolError(BOUNDARY_REFUSALS.notes());
      }
      const ids = boundaryEvidence(ctx, args);
      const refSha = resolveRevision(ctx, args, BOUNDARY_REFUSALS.revision);
      const write = ctx.db.transaction(() => {
        const result = ctx.db
          .prepare(
            `INSERT INTO runtime_boundaries
               (from_runtime, from_language, to_runtime, mechanism, notes, origin, withdrawn, ref_sha, session_id)
             VALUES (?, ?, ?, ?, ?, 'recorded', 0, ?, ?)`,
          )
          .run(
            edge.from_runtime,
            fromLanguage,
            edge.to_runtime,
            edge.mechanism,
            notes,
            refSha,
            sessionId,
          );
        const link = ctx.db.prepare(
          "INSERT INTO runtime_boundary_evidence (boundary_id, evidence_id) VALUES (?, ?)",
        );
        for (const id of ids) link.run(result.lastInsertRowid, id);
        return result.lastInsertRowid;
      });
      return ok({ id: Number(write()), ...edge, origin: "recorded", ref_sha: refSha });
    },
  },
  {
    name: "withdraw_runtime_boundary",
    description:
      "Withdraw a crossing from the runtime boundary map: the edge named by from_runtime, to_runtime and mechanism, which has to be on the map now, with an optional one-line reason of at most 400 UTF-8 bytes. The withdrawal is a new row and the earlier rows are kept; recording the edge again puts it back. Returns a receipt.",
    inputSchema: {
      type: "object",
      properties: { ...EDGE_PROPERTIES, reason: { type: "string" }, ref_sha: { type: "string" } },
      required: ["from_runtime", "to_runtime", "mechanism", "ref_sha"],
      additionalProperties: false,
    },
    handler: (args, ctx) => {
      const sessionId = requireActiveSession(ctx, "withdraw_runtime_boundary");
      const from = requireString(args, "from_runtime").trim();
      const to = requireString(args, "to_runtime").trim();
      const mechanism = requireString(args, "mechanism").trim();
      const standing = readRuntimeBoundaries(ctx.db).rows.find(
        (row) => row.from_runtime === from && row.to_runtime === to && row.mechanism === mechanism,
      );
      if (!standing) throw new ToolError(WITHDRAW_REFUSALS.noEdge(from, to, mechanism));
      const reason = optTrimmed(args, "reason");
      if (
        reason !== null &&
        (byteLength(reason) > NOTES_CAP || !isOneLine(reason, NOTES_CAP, true))
      ) {
        throw new ToolError(WITHDRAW_REFUSALS.reason());
      }
      const refSha = resolveRevision(ctx, args, WITHDRAW_REFUSALS.revision);
      const result = ctx.db
        .prepare(
          `INSERT INTO runtime_boundaries
             (from_runtime, from_language, to_runtime, mechanism, notes, origin, withdrawn, ref_sha, session_id)
           VALUES (?, ?, ?, ?, ?, 'recorded', 1, ?, ?)`,
        )
        .run(from, standing.from_language, to, mechanism, reason, refSha, sessionId);
      return ok({ id: Number(result.lastInsertRowid), withdrawn: true, ref_sha: refSha });
    },
  },
  {
    name: "get_runtime_boundaries",
    description:
      "Read the runtime boundary map: the effective crossing for each (from_runtime, to_runtime, mechanism) as {id, from_runtime, from_language, to_runtime, mechanism, notes, origin (recorded or imported), ref_sha, session_id, recorded_at, evidence_ids}, ordered by edge, and how many edges were withdrawn. An imported crossing carries no evidence. Every row is authored by a model and is served whole; model_calls is 0. It needs no session and writes nothing.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
    handler: (_args, ctx) => {
      const reading = readRuntimeBoundaries(ctx.db);
      const evidenceOf = ctx.db.prepare(
        "SELECT evidence_id FROM runtime_boundary_evidence WHERE boundary_id = ? ORDER BY evidence_id",
      );
      return ok({
        boundaries: reading.rows.map((row) => ({
          id: row.id,
          from_runtime: row.from_runtime,
          from_language: row.from_language,
          to_runtime: row.to_runtime,
          mechanism: row.mechanism,
          notes: row.notes,
          origin: row.origin,
          ref_sha: row.ref_sha,
          session_id: row.session_id,
          recorded_at: row.recorded_at,
          evidence_ids: (evidenceOf.all(row.id) as Array<{ evidence_id: number }>).map(
            (link) => link.evidence_id,
          ),
        })),
        withdrawn: reading.withdrawn,
        authored: "model" as const,
        model_calls: 0,
      });
    },
  },
  {
    name: "record_territory_disposition",
    description:
      "Record whether a territory of concern-territories.md applies to the project, by its id (T1, T2, …): disposition 'applies' or 'disqualified'. A disqualified territory names the condition that rules it out, one paragraph of at most 400 UTF-8 bytes, and may point at the open question that records the doubt. The record is append-only: the newest row per territory is the effective one, and a correction is a new row. Returns a receipt.",
    inputSchema: {
      type: "object",
      properties: {
        territory: { type: "string", enum: [...TERRITORY_IDS] },
        disposition: { type: "string", enum: [...TERRITORY_DISPOSITIONS] },
        condition: { type: "string" },
        open_question_id: { type: "integer" },
        ref_sha: { type: "string" },
      },
      required: ["territory", "disposition", "ref_sha"],
      additionalProperties: false,
    },
    handler: (args, ctx) => {
      const sessionId = requireActiveSession(ctx, "record_territory_disposition");
      const territory = requireString(args, "territory").trim();
      if (!isTerritoryId(territory)) throw new ToolError(TERRITORY_REFUSALS.territory());
      const disposition = requireEnum(args, "disposition", TERRITORY_DISPOSITIONS);
      const condition = optTrimmed(args, "condition");
      if (disposition === "disqualified" && condition === null) {
        throw new ToolError(TERRITORY_REFUSALS.needsCondition());
      }
      if (
        condition !== null &&
        (byteLength(condition) > REASON_CAP || !isOneParagraph(condition))
      ) {
        throw new ToolError(TERRITORY_REFUSALS.condition());
      }
      const rawQuestion = args.open_question_id;
      let questionId: number | null = null;
      if (rawQuestion != null) {
        if (typeof rawQuestion !== "number" || !Number.isInteger(rawQuestion)) {
          throw new ToolError("expected integer for open_question_id");
        }
        questionId = rawQuestion;
        if (!ctx.db.prepare("SELECT 1 FROM open_questions WHERE id = ?").get(questionId)) {
          throw new ToolError(TERRITORY_REFUSALS.noQuestion(questionId));
        }
      }
      const refSha = resolveRevision(ctx, args, TERRITORY_REFUSALS.revision);
      const result = ctx.db
        .prepare(
          `INSERT INTO territory_dispositions (territory, disposition, condition, open_question_id, ref_sha, session_id)
           VALUES (?, ?, ?, ?, ?, ?)`,
        )
        .run(territory, disposition, condition, questionId, refSha, sessionId);
      return ok({ id: Number(result.lastInsertRowid), territory, disposition, ref_sha: refSha });
    },
  },
];
