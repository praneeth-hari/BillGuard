export interface QueuedUpload {
  blob: Blob;
  name: string;
  type: string;
  savedAt: number;
}

const DB_NAME = "billguard-offline";
const DB_VERSION = 1;
const STORE_NAME = "queued_uploads";
const RECORD_KEY = "current";
export const OFFLINE_QUEUE_TTL_MS = 24 * 60 * 60 * 1000;

function openQueueDb(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === "undefined") {
      reject(new Error("IndexedDB unavailable"));
      return;
    }
    const req = indexedDB.open(DB_NAME, DB_VERSION);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(STORE_NAME)) {
        db.createObjectStore(STORE_NAME, { keyPath: "key" });
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error ?? new Error("Failed to open IndexedDB"));
  });
}

export async function saveQueuedUpload(file: File, now: number = Date.now()): Promise<QueuedUpload> {
  const db = await openQueueDb();
  const entry: QueuedUpload = {
    blob: file,
    name: file.name,
    type: file.type || "application/octet-stream",
    savedAt: now,
  };
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      const store = tx.objectStore(STORE_NAME);
      store.put({ key: RECORD_KEY, ...entry });
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error("Failed to save queued upload"));
    });
  } finally {
    db.close();
  }
  return entry;
}

export async function clearQueuedUpload(): Promise<void> {
  const db = await openQueueDb();
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readwrite");
      tx.objectStore(STORE_NAME).delete(RECORD_KEY);
      tx.oncomplete = () => resolve();
      tx.onerror = () => reject(tx.error ?? new Error("Failed to clear queued upload"));
    });
  } finally {
    db.close();
  }
}

export async function getQueuedUpload(now: number = Date.now()): Promise<QueuedUpload | null> {
  const db = await openQueueDb();
  let record: (QueuedUpload & { key: string }) | undefined;
  try {
    record = await new Promise<(QueuedUpload & { key: string }) | undefined>((resolve, reject) => {
      const tx = db.transaction(STORE_NAME, "readonly");
      const req = tx.objectStore(STORE_NAME).get(RECORD_KEY);
      req.onsuccess = () => resolve(req.result as (QueuedUpload & { key: string }) | undefined);
      req.onerror = () => reject(req.error ?? new Error("Failed to read queued upload"));
    });
  } finally {
    db.close();
  }

  if (!record) return null;
  if (now - record.savedAt > OFFLINE_QUEUE_TTL_MS) {
    await clearQueuedUpload();
    return null;
  }
  return {
    blob: record.blob,
    name: record.name,
    type: record.type,
    savedAt: record.savedAt,
  };
}

export function queuedUploadToFile(item: QueuedUpload): File {
  return new File([item.blob], item.name, {
    type: item.type || "application/octet-stream",
    lastModified: item.savedAt,
  });
}

export function isOfflineNetworkError(err: unknown): boolean {
  if (typeof navigator !== "undefined" && navigator.onLine === false) {
    return true;
  }
  return err instanceof TypeError;
}
