import { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import { getBill, uploadBill } from "./api";
import { ProgressScreen } from "./components/ProgressScreen";
import { ReportHeader } from "./components/ReportHeader";
import { ResultsScreen } from "./components/ResultsScreen";
import { UploadScreen } from "./components/UploadScreen";
import { useT } from "./i18n";
import {
  clearBillHistory,
  getBillHistory,
  saveBillToHistory,
} from "./lib/billHistory";
import type { BillHistoryEntry } from "./lib/billHistory";
import {
  clearQueuedUpload,
  getQueuedUpload,
  isOfflineNetworkError,
  queuedUploadToFile,
  saveQueuedUpload,
} from "./lib/offlineQueue";
import type { QueuedUpload } from "./lib/offlineQueue";
import type { BillResult, BillStatus } from "./types";

const AccuracyScreen = lazy(() =>
  import("./components/AccuracyScreen").then((m) => ({ default: m.AccuracyScreen })),
);
const ComplaintScreen = lazy(() =>
  import("./components/ComplaintScreen").then((m) => ({ default: m.ComplaintScreen })),
);

type Screen = "upload" | "progress" | "results" | "complaint" | "expired" | "accuracy";

function isAccuracyPath(pathname: string): boolean {
  return /^\/accuracy\/?$/.test(pathname);
}

function parseBillIdFromPath(pathname: string): string | null {
  // Any id-shaped segment is looked up; old numeric links get the API's 404 ("expired").
  const match = pathname.match(/^\/bills\/([A-Za-z0-9_-]{1,64})\/?$/);
  return match ? match[1] : null;
}

export function App() {
  const { lang, t } = useT();
  const [screen, setScreen] = useState<Screen>("upload");
  const [billId, setBillId] = useState<string | null>(null);
  const [status, setStatus] = useState<BillStatus>("uploaded");
  const [bill, setBill] = useState<BillResult | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isWakingUp, setIsWakingUp] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [queuedUpload, setQueuedUpload] = useState<QueuedUpload | null>(null);
  const [history, setHistory] = useState<BillHistoryEntry[]>(() => getBillHistory());
  const drainingQueueRef = useRef(false);

  const loadBillFromId = useCallback(
    async (id: string) => {
      setBillId(id);
      setError(null);
      const wakeTimer = window.setTimeout(() => setIsWakingUp(true), 10000);
      try {
        const data = await getBill(id, lang);
        setStatus(data.status);
        setBill(data);
        if (data.status === "done") {
          setHistory(saveBillToHistory(data));
          setScreen("results");
        } else {
          setScreen("progress");
        }
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : "";
        if (msg.includes("404") || msg.toLowerCase().includes("not found")) {
          setScreen("expired");
        } else {
          setError(msg || t.expiredDefaultMessage);
          setScreen("expired");
        }
      } finally {
        window.clearTimeout(wakeTimer);
        setIsWakingUp(false);
      }
    },
    [lang, t.expiredDefaultMessage],
  );

  const submitQueuedOrFile = useCallback(async (file: File, fromQueue: boolean) => {
    setIsSubmitting(true);
    setError(null);
    setIsWakingUp(false);
    const wakeTimer = window.setTimeout(() => setIsWakingUp(true), 10000);
    try {
      if (typeof navigator !== "undefined" && navigator.onLine === false) {
        const saved = await saveQueuedUpload(file);
        setQueuedUpload(saved);
        return;
      }
      const res = await uploadBill(file);
      if (fromQueue) {
        await clearQueuedUpload();
        setQueuedUpload(null);
      }
      setBillId(res.bill_id);
      setStatus((res.status as BillStatus) ?? "queued");
      setBill(null);
      window.history.pushState(null, "", `/bills/${res.bill_id}`);
      setScreen("progress");
    } catch (err: unknown) {
      if (isOfflineNetworkError(err)) {
        const saved = await saveQueuedUpload(file);
        setQueuedUpload(saved);
      } else if (!fromQueue) {
        setError(err instanceof Error ? err.message : t.uploadFailed);
      }
    } finally {
      window.clearTimeout(wakeTimer);
      setIsWakingUp(false);
      setIsSubmitting(false);
    }
  }, [t.uploadFailed]);

  const drainOfflineQueue = useCallback(async () => {
    if (drainingQueueRef.current) return;
    if (typeof navigator !== "undefined" && navigator.onLine === false) return;
    drainingQueueRef.current = true;
    try {
      const pending = await getQueuedUpload();
      if (!pending) {
        setQueuedUpload(null);
        return;
      }
      setQueuedUpload(pending);
      await submitQueuedOrFile(queuedUploadToFile(pending), true);
    } catch {
      // ignore IndexedDB errors
    } finally {
      drainingQueueRef.current = false;
    }
  }, [submitQueuedOrFile]);

  useEffect(() => {
    const initialId = parseBillIdFromPath(window.location.pathname);
    if (isAccuracyPath(window.location.pathname)) {
      setScreen("accuracy");
    } else if (initialId !== null) {
      void loadBillFromId(initialId);
    } else {
      void getQueuedUpload()
        .then((pending) => {
          setQueuedUpload(pending);
          if (pending && (typeof navigator === "undefined" || navigator.onLine !== false)) {
            void drainOfflineQueue();
          }
        })
        .catch(() => {
          // ignore IndexedDB errors
        });
    }

    function handlePopState() {
      const id = parseBillIdFromPath(window.location.pathname);
      if (isAccuracyPath(window.location.pathname)) {
        setScreen("accuracy");
      } else if (id !== null) {
        void loadBillFromId(id);
      } else {
        setScreen("upload");
        setBillId(null);
        setBill(null);
        setError(null);
        setHistory(getBillHistory());
      }
    }

    function handleOnline() {
      void drainOfflineQueue();
    }

    window.addEventListener("popstate", handlePopState);
    window.addEventListener("online", handleOnline);
    return () => {
      window.removeEventListener("popstate", handlePopState);
      window.removeEventListener("online", handleOnline);
    };
  }, [loadBillFromId, drainOfflineQueue]);

  useEffect(() => {
    if (screen !== "results" || billId === null) {
      return;
    }
    let cancelled = false;
    getBill(billId, lang)
      .then((data) => {
        if (!cancelled) {
          setStatus(data.status);
          setBill(data);
        }
      })
      .catch(() => {
        // ignore background refetch errors when switching language
      });
    return () => {
      cancelled = true;
    };
  }, [lang, screen, billId]);

  useEffect(() => {
    if (screen !== "progress" || billId === null) {
      return;
    }

    let cancelled = false;
    async function poll() {
      if (billId === null) return;
      try {
        const data = await getBill(billId, lang);
        if (cancelled) return;
        setStatus(data.status);
        setBill(data);
        if (data.status === "done") {
          setHistory(saveBillToHistory(data));
          setScreen("results");
        }
      } catch (err: unknown) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : t.couldNotFetchStatus);
        }
      }
    }

    void poll();
    const timer = window.setInterval(poll, 2000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [screen, billId, lang, t.couldNotFetchStatus]);

  async function handleUpload(file: File) {
    if (queuedUpload && !window.confirm(t.offlineReplaceConfirm)) {
      return;
    }
    await submitQueuedOrFile(file, false);
  }

  async function handleRemoveQueued() {
    await clearQueuedUpload();
    setQueuedUpload(null);
  }

  function handleOpenHistoryBill(id: string) {
    window.history.pushState(null, "", `/bills/${id}`);
    void loadBillFromId(id);
  }

  function handleClearHistory() {
    clearBillHistory();
    setHistory([]);
  }

  function handleShowAccuracy(event: { preventDefault: () => void }) {
    event.preventDefault();
    window.history.pushState(null, "", "/accuracy");
    setScreen("accuracy");
  }

  function handleReset() {
    window.history.pushState(null, "", "/");
    setScreen("upload");
    setBillId(null);
    setBill(null);
    setStatus("uploaded");
    setError(null);
    setHistory(getBillHistory());
  }

  return (
    <div className="app-shell">
      <main className="app-main">
        {isWakingUp && (
          <div className="notice notice-warn no-print" role="status">
            {t.wakingUpNotice}
          </div>
        )}

        {screen === "upload" && (
          <UploadScreen
            onUpload={handleUpload}
            isSubmitting={isSubmitting}
            error={error}
            queuedUpload={queuedUpload}
            onRemoveQueued={() => void handleRemoveQueued()}
            history={history}
            onOpenHistoryBill={handleOpenHistoryBill}
            onClearHistory={handleClearHistory}
          />
        )}

        {screen === "progress" && billId !== null && (
          <ProgressScreen billId={billId} status={status} error={error} onRetry={handleReset} />
        )}

        {screen === "results" && bill && (
          <ResultsScreen
            bill={bill}
            onDraftComplaint={() => setScreen("complaint")}
            onStartOver={handleReset}
          />
        )}

        {screen === "complaint" && bill && (
          <Suspense fallback={null}>
            <ComplaintScreen billId={bill.bill_id} flags={bill.flags} onBack={() => setScreen("results")} />
          </Suspense>
        )}

        {screen === "accuracy" && (
          <Suspense fallback={null}>
            <AccuracyScreen onBack={handleReset} />
          </Suspense>
        )}

        {screen === "expired" && (
          <section className="report-sheet" aria-labelledby="expired-heading">
            <ReportHeader title={t.expiredTitle} subtitle={t.expiredSubtitle} />
            <div className="sheet-body">
              <div className="notice notice-grey" role="status">
                <h2 id="expired-heading">{t.expiredHeading}</h2>
                <p>{error && !error.includes("404") ? error : t.expiredBody}</p>
              </div>
              <button type="button" className="btn btn-indigo" onClick={handleReset}>
                {t.checkNewBill}
              </button>
            </div>
          </section>
        )}
      </main>

      {screen !== "results" && (
        <footer className="app-footer no-print">
          {t.printDisclaimer}{" "}
          {screen !== "accuracy" && (
            <a href="/accuracy" onClick={handleShowAccuracy}>
              {t.accuracyLink}
            </a>
          )}
        </footer>
      )}
    </div>
  );
}
