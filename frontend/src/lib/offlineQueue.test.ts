import "fake-indexeddb/auto";
import { afterEach, describe, expect, it } from "vitest";
import {
  clearQueuedUpload,
  getQueuedUpload,
  OFFLINE_QUEUE_TTL_MS,
  queuedUploadToFile,
  saveQueuedUpload,
} from "./offlineQueue";

afterEach(async () => {
  await clearQueuedUpload();
});

describe("offlineQueue", () => {
  it("stores a file in IndexedDB and converts it back to File", async () => {
    const file = new File(["bill-bytes"], "my-bill.png", { type: "image/png" });
    const now = 1_700_000_000_000;
    await saveQueuedUpload(file, now);

    const queued = await getQueuedUpload(now + 1000);
    expect(queued).not.toBeNull();
    expect(queued!.name).toBe("my-bill.png");
    expect(queued!.type).toBe("image/png");
    const restored = queuedUploadToFile(queued!);
    expect(restored.name).toBe("my-bill.png");
  });

  it("deletes queued upload when cleared", async () => {
    const file = new File(["bill-bytes"], "my-bill.png", { type: "image/png" });
    await saveQueuedUpload(file, 1_700_000_000_000);
    await clearQueuedUpload();
    expect(await getQueuedUpload(1_700_000_000_000)).toBeNull();
  });

  it("auto-deletes queued upload older than 24 hours", async () => {
    const file = new File(["bill-bytes"], "old-bill.png", { type: "image/png" });
    const savedAt = 1_700_000_000_000;
    await saveQueuedUpload(file, savedAt);

    const expired = await getQueuedUpload(savedAt + OFFLINE_QUEUE_TTL_MS + 1);
    expect(expired).toBeNull();
  });
});
