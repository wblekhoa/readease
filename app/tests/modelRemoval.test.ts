/** RE-VOICE-020: removing a library, the VieNeu build in use included.
 *
 * The engine calls are passed in, so each step can be made to fail and the
 * order of what was asked of the engine can be read back. */
import assert from "node:assert/strict";
import { setLanguage } from "../src/i18n.ts";
import { test } from "node:test";

import { downloadEndNote, endBuildDownload, removeModel, settleBuildDownload, type RemovalCalls } from "../src/ui/modelRemoval.ts";
import type { ModelStatus } from "../src/ui/readingSources.ts";

const MB = 1_000_000;
const BOTH: ModelStatus = { ready: true, precision: "fp32", installed: { fp32: 626 * MB, int8: 331 * MB } };
const ALONE: ModelStatus = { ready: true, precision: "fp32", installed: { fp32: 626 * MB } };

type Step = "set_precision" | "restart" | "status" | "remove";

/** Fake engine calls: a log of what was asked, and a step that fails. */
function engine(options: {
  fail?: Step;
  /** Fails only the n-th call of `fail` (1-based); every call when absent. */
  failAt?: number;
  after?: ModelStatus;
  removed?: boolean;
  failRollback?: boolean;
} = {}) {
  const log: string[] = [];
  const seen: Record<string, number> = {};
  const step = (name: Step, detail = "") => {
    log.push(detail ? `${name}:${detail}` : name);
    seen[name] = (seen[name] ?? 0) + 1;
    const rollingBack = name !== "remove" && log.filter((entry) => entry.startsWith("set_precision")).length > 1;
    if (options.failRollback && rollingBack) throw new Error(`${name} failed`);
    if (options.fail === name && (options.failAt === undefined || options.failAt === seen[name])) {
      throw new Error(`${name} failed`);
    }
  };
  const calls: RemovalCalls = {
    setPrecision: async (precision) => step("set_precision", precision),
    restart: async () => step("restart"),
    status: async () => {
      step("status");
      return options.after ?? { ...BOTH, precision: "int8" };
    },
    remove: async (params) => {
      step("remove", Object.values(params).join(","));
      return { removed: options.removed ?? true };
    },
    onRestarting: () => log.push("message:restarting"),
  };
  return { calls, log };
}

test("removal: the VieNeu build in use goes after the other build takes over and comes up ready", async () => {
  const { calls, log } = engine();
  assert.deepEqual(await removeModel("vieneu-fp32", BOTH, calls), { kind: "removed" });
  assert.deepEqual(log, ["set_precision:int8", "message:restarting", "restart", "status", "remove:fp32"]);
});

test("removal: a build not in use, another library, or the translator is removed directly", async () => {
  for (const [id, param] of [["vieneu-int8", "int8"], ["kokoro", "english"], ["voxcpm", "voxcpm"], ["translator", "translator"]] as const) {
    const { calls, log } = engine();
    assert.deepEqual(await removeModel(id, BOTH, calls), { kind: "removed" }, id);
    assert.deepEqual(log, [`remove:${param}`], id);
  }
  // The build in use with no other build on disk: no switch, a plain removal.
  const { calls, log } = engine();
  assert.deepEqual(await removeModel("vieneu-fp32", ALONE, calls), { kind: "removed" });
  assert.deepEqual(log, ["remove:fp32"]);
});

test("removal: a spare build that is not whole on disk is not switched to", async () => {
  const cut = { ...BOTH, installed: { fp32: 626 * MB, int8: 120 * MB } };
  const { calls, log } = engine();
  await removeModel("vieneu-fp32", cut, calls);
  assert.deepEqual(log, ["remove:fp32"]);
});

const ROLLBACK = ["set_precision:fp32", "restart"];
for (const [point, options] of [
  ["setting the precision fails", { fail: "set_precision" as const, failAt: 1 }],
  ["the restart fails", { fail: "restart" as const, failAt: 1 }],
  ["the status cannot be read", { fail: "status" as const }],
  ["the other build does not come up ready", { after: { ...BOTH, precision: "int8", ready: false } }],
  ["the engine comes back on the old build", { after: BOTH }],
] as const) {
  test(`removal: when ${point}, the precision is set back, the engine restarted and nothing removed`, async () => {
    const { calls, log } = engine(options);
    assert.deepEqual(await removeModel("vieneu-fp32", BOTH, calls), { kind: "switch_failed", restored: true });
    assert.ok(!log.some((entry) => entry.startsWith("remove")), `nothing removed: ${log.join(" ")}`);
    assert.deepEqual(log.slice(-ROLLBACK.length), ROLLBACK, `rolled back: ${log.join(" ")}`);
  });
}

test("removal: a rollback that fails too still removes nothing and says it was not restored", async () => {
  const { calls, log } = engine({ fail: "restart", failAt: 1, failRollback: true });
  assert.deepEqual(await removeModel("vieneu-fp32", BOTH, calls), { kind: "switch_failed", restored: false });
  assert.ok(!log.some((entry) => entry.startsWith("remove")));
});

test("removal: the engine answering removed:false is told apart from a removal", async () => {
  const { calls } = engine({ removed: false });
  assert.deepEqual(await removeModel("voxcpm", BOTH, calls), { kind: "not_removed" });
  const after = engine({ removed: false });
  assert.deepEqual(await removeModel("translator", BOTH, after.calls), { kind: "not_removed" });
});

test("removal: a remove that throws after a good switch reports the error and keeps the switch", async () => {
  const { calls, log } = engine({ fail: "remove" });
  const outcome = await removeModel("vieneu-fp32", BOTH, calls);
  assert.equal(outcome.kind, "failed");
  // Both builds are still whole: the engine stays on the one that came up ready.
  assert.deepEqual(log, ["set_precision:int8", "message:restarting", "restart", "status", "remove:fp32"]);
});

// A VieNeu build download that starts on the other build sets the precision to it and restarts the
// engine; a download that does not finish must leave the Mac reading with what it read before.
function restoring(options: { failSetting?: boolean; failRestart?: boolean; installed?: ModelStatus["installed"]; whole?: ModelStatus["whole"]; failStatus?: boolean } = {}) {
  const log: string[] = [];
  return {
    log,
    calls: {
      status: async (): Promise<ModelStatus> => {
        if (options.failStatus) throw new Error("status failed");
        return { ready: false, precision: "int8", installed: options.installed ?? BOTH.installed, ...(options.whole ? { whole: options.whole } : {}) };
      },
      setPrecision: async (precision: string) => {
        log.push(`set_precision:${precision}`);
        if (options.failSetting) throw new Error("set failed");
      },
      restart: async () => {
        log.push("restart");
        if (options.failRestart) throw new Error("restart failed");
      },
    },
  };
}

for (const end of ["cancelled", "failed"] as const) {
  test(`build download: when it is ${end}, the precision in use before is set back and the engine restarted`, async () => {
    const { calls, log } = restoring();
    assert.deepEqual(await endBuildDownload(end, "fp32", calls), { kind: "restored" });
    assert.deepEqual(log, ["set_precision:fp32", "restart"]);
  });
}

test("build download: a finished download changes nothing and asks nothing of the engine", async () => {
  const { calls, log } = restoring();
  assert.deepEqual(await endBuildDownload("done", "fp32", calls), { kind: "kept" });
  assert.deepEqual(log, []);
});

test("build download: with no earlier precision (none was switched) nothing is restored", async () => {
  const { calls, log } = restoring();
  assert.deepEqual(await endBuildDownload("cancelled", null, calls), { kind: "kept" });
  assert.deepEqual(log, []);
});

test("build download: a restore that fails is told apart, whether setting or restarting failed", async () => {
  for (const options of [{ failSetting: true }, { failRestart: true }]) {
    const { calls } = restoring(options);
    assert.deepEqual(await endBuildDownload("cancelled", "fp32", calls), { kind: "restore_failed" });
  }
});

test("build download: the earlier build is put back only when it is whole on disk", async () => {
  // Only the build being fetched is here (the earlier one was never downloaded): nothing to put back.
  const { calls, log } = restoring({ installed: { int8: 100 * MB } });
  assert.deepEqual(await endBuildDownload("cancelled", "fp32", calls), { kind: "kept", none: true });
  assert.deepEqual(log, []);
  // A cut-off earlier build is not whole either, but the other one is: there is a build to choose.
  const cut = restoring({ installed: { fp32: 100 * MB, int8: 331 * MB }, whole: { fp32: false, int8: true } });
  assert.deepEqual(await endBuildDownload("failed", "fp32", cut.calls), { kind: "kept", none: false });
  assert.deepEqual(cut.log, []);
});

test("build download: when the status cannot be read, the earlier build is not put back", async () => {
  for (const end of ["cancelled", "failed"] as const) {
    const { calls, log } = restoring({ failStatus: true });
    assert.deepEqual(await endBuildDownload(end, "fp32", calls), { kind: "kept" });
    assert.deepEqual(log, []);
  }
});

test("build download note: kept after a switch asks for a build in the library, set back keeps the plain note, in both languages", () => {
  try {
    setLanguage("vi");
    assert.equal(downloadEndNote({ kind: "kept" }, "cancelled", true, "Đã huỷ tải. Bản đang dùng giữ nguyên."), "Đã huỷ tải. Hãy chọn bản dùng trong Thư viện giọng.");
    assert.equal(downloadEndNote({ kind: "restored" }, "cancelled", true, "Đã huỷ tải. Bản đang dùng giữ nguyên."), "Đã huỷ tải. Bản đang dùng giữ nguyên.");
    assert.equal(downloadEndNote({ kind: "kept" }, "failed", true, null), "Hãy chọn bản dùng trong Thư viện giọng.");
    setLanguage("en");
    assert.equal(downloadEndNote({ kind: "kept" }, "cancelled", true, "unchanged"), "Download cancelled. Choose a build under Voice libraries.");
    assert.equal(downloadEndNote({ kind: "kept" }, "failed", true, "No network."), "No network. Choose a build under Voice libraries.");
    assert.equal(downloadEndNote({ kind: "restored" }, "failed", true, "No network."), "No network.");
    // No switch was made, or the download finished: nothing changed, the note stays as it was.
    assert.equal(downloadEndNote({ kind: "kept" }, "cancelled", false, "Download cancelled. The build in use is unchanged."), "Download cancelled. The build in use is unchanged.");
    assert.equal(downloadEndNote({ kind: "kept" }, "done", true, null), null);
  } finally {
    setLanguage("vi");
  }
});

test("build download note: a message without an ending mark still reads as a sentence before the choose-a-build line", () => {
  try {
    setLanguage("en");
    assert.equal(downloadEndNote({ kind: "kept" }, "failed", true, "No network"), "No network. Choose a build under Voice libraries.");
    assert.equal(downloadEndNote({ kind: "kept" }, "failed", true, "No network "), "No network. Choose a build under Voice libraries.");
    assert.equal(downloadEndNote({ kind: "kept" }, "failed", true, "Out of space!"), "Out of space! Choose a build under Voice libraries.");
    setLanguage("vi");
    assert.equal(downloadEndNote({ kind: "kept" }, "failed", true, "Không có mạng"), "Không có mạng. Hãy chọn bản dùng trong Thư viện giọng.");
  } finally {
    setLanguage("vi");
  }
});

test("build download note: when setting the precision itself failed nothing switched, so no build is asked for", async () => {
  try {
    setLanguage("en");
    const { calls, log } = restoring();
    // `previous` is null: the switch never happened, so there is nothing to put back or to choose.
    assert.equal(await settleBuildDownload("failed", null, "The engine did not answer.", calls), "The engine did not answer.");
    assert.deepEqual(log, []);
    // After a switch that could not be put back, the person is asked to choose when another build is whole.
    const status = restoring({ installed: { fp32: 10 * MB, int8: 331 * MB }, whole: { fp32: false, int8: true } });
    assert.equal(await settleBuildDownload("failed", "fp32", "No network.", status.calls), "No network. Choose a build under Voice libraries.");
  } finally {
    setLanguage("vi");
  }
});

test("build download: whole comes from the engine's word, not the bytes", async () => {
  // Cut off at 300 MB of fp32 (over the old byte share) and the engine says it is not whole.
  const calls = {
    ...restoring().calls,
    status: async (): Promise<ModelStatus> => ({ ready: false, precision: "int8", installed: { fp32: 300 * MB, int8: 100 * MB }, whole: { fp32: false, int8: false } }),
  };
  assert.deepEqual(await endBuildDownload("cancelled", "fp32", calls), { kind: "kept", none: true });
  // Whole at 157 MiB, under the old share: it is put back.
  const small = restoring();
  small.calls.status = async () => ({ ready: false, precision: "fp32", installed: { fp32: 626 * MB, int8: 157 * 1024 * 1024 }, whole: { fp32: false, int8: true } });
  assert.deepEqual(await endBuildDownload("cancelled", "int8", small.calls), { kind: "restored" });
});

test("build download note: with no build usable at all the note does not ask for a choice, in both languages", async () => {
  try {
    const { calls } = restoring({ installed: { int8: 100 * MB } });
    setLanguage("vi");
    assert.equal(await settleBuildDownload("cancelled", "fp32", "Đã huỷ tải. Bản đang dùng giữ nguyên.", calls), "Đã huỷ tải. Chưa có bản giọng tiếng Việt nào dùng được.");
    assert.equal(await settleBuildDownload("failed", "fp32", "Không có mạng", calls), "Không có mạng. Chưa có bản giọng tiếng Việt nào dùng được.");
    setLanguage("en");
    assert.equal(await settleBuildDownload("cancelled", "fp32", "x", calls), "Download cancelled. No Vietnamese voice build is ready yet.");
    assert.equal(await settleBuildDownload("failed", "fp32", "No network.", calls), "No network. No Vietnamese voice build is ready yet.");
  } finally {
    setLanguage("vi");
  }
});
