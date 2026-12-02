import { Suspense, lazy, useCallback, useEffect, useState } from "react";
import { getBill, uploadBill } from "./api";
import { ProgressScreen } from "./components/ProgressScreen";
import { ReportHeader } from "./components/ReportHeader";
import { ResultsScreen } from "./components/ResultsScreen";
import { UploadScreen } from "./components/UploadScreen";
import { useT } from "./i18n";
import type { BillResult, BillStatus } from "./types";

const ComplaintScreen = lazy(() =>
  import("./components/ComplaintScreen").then((m) => ({ default: m.ComplaintScreen })),
);

type Screen = "upload" | "progress" | "results" | "complaint" | "expired";

function parseBillIdFromPath(pathname: string): number | null {
  const match = pathname.match(/^\/bills\/(\d+)\/?$/);
  if (!match) return null;
  const parsed = Number(match[1]);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : null;
}

export function App() {
  const { lang, t } = useT();
  const [screen, setScreen] = useState<Screen>("upload");
  const [billId, setBillId] = useState<number | null>(null);
  const [status, setStatus] = useState<BillStatus>("uploaded");
  const [bill, setBill] = useState<BillResult | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isWakingUp, setIsWakingUp] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadBillFromId = useCallback(
    async (id: number) => {
      setBillId(id);
      setError(null);
      const wakeTimer = window.setTimeout(() => setIsWakingUp(true), 10000);
      try {
        const data = await getBill(id, lang);
        setStatus(data.status);
        setBill(data);
        setScreen(data.status === "done" ? "results" : "progress");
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

  useEffect(() => {
    const initialId = parseBillIdFromPath(window.location.pathname);
    if (initialId !== null) {
      void loadBillFromId(initialId);
    }

    function handlePopState() {
      const id = parseBillIdFromPath(window.location.pathname);
      if (id !== null) {
        void loadBillFromId(id);
      } else {
        setScreen("upload");
        setBillId(null);
        setBill(null);
        setError(null);
      }
    }

    window.addEventListener("popstate", handlePopState);
    return () => window.removeEventListener("popstate", handlePopState);
  }, [loadBillFromId]);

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
    setIsSubmitting(true);
    setError(null);
    setIsWakingUp(false);
    const wakeTimer = window.setTimeout(() => setIsWakingUp(true), 10000);
    try {
      const res = await uploadBill(file);
      setBillId(res.bill_id);
      setStatus((res.status as BillStatus) ?? "queued");
      setBill(null);
      window.history.pushState(null, "", `/bills/${res.bill_id}`);
      setScreen("progress");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : t.uploadFailed);
    } finally {
      window.clearTimeout(wakeTimer);
      setIsWakingUp(false);
      setIsSubmitting(false);
    }
  }

  function handleReset() {
    window.history.pushState(null, "", "/");
    setScreen("upload");
    setBillId(null);
    setBill(null);
    setStatus("uploaded");
    setError(null);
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
          <UploadScreen onUpload={handleUpload} isSubmitting={isSubmitting} error={error} />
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
            <ComplaintScreen billId={bill.bill_id} onBack={() => setScreen("results")} />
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
        <footer className="app-footer no-print">{t.printDisclaimer}</footer>
      )}
    </div>
  );
}
