import { useEffect, useState } from "react";
import { getBill, uploadBill } from "./api";
import { ComplaintScreen } from "./components/ComplaintScreen";
import { ProgressScreen } from "./components/ProgressScreen";
import { ResultsScreen } from "./components/ResultsScreen";
import { UploadScreen } from "./components/UploadScreen";
import type { BillResult, BillStatus } from "./types";

type Screen = "upload" | "progress" | "results" | "complaint";

export function App() {
  const [screen, setScreen] = useState<Screen>("upload");
  const [billId, setBillId] = useState<number | null>(null);
  const [status, setStatus] = useState<BillStatus>("uploaded");
  const [bill, setBill] = useState<BillResult | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isWakingUp, setIsWakingUp] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (screen !== "progress" || billId === null) {
      return;
    }

    let cancelled = false;
    async function poll() {
      if (billId === null) return;
      try {
        const data = await getBill(billId);
        if (cancelled) return;
        setStatus(data.status);
        setBill(data);
        if (data.status === "done") {
          setScreen("results");
        }
      } catch (err: unknown) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Could not fetch audit status.");
        }
      }
    }

    poll();
    const timer = window.setInterval(poll, 2000);
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [screen, billId]);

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
      setScreen("progress");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      window.clearTimeout(wakeTimer);
      setIsWakingUp(false);
      setIsSubmitting(false);
    }
  }

  function handleReset() {
    setScreen("upload");
    setBillId(null);
    setBill(null);
    setStatus("uploaded");
    setError(null);
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            ✓
          </span>
          <div>
            <h1>BillGuard</h1>
            <p className="brand-sub">Medical &amp; Pharmacy Bill Auditor</p>
          </div>
        </div>
      </header>

      <main className="app-main">
        {isWakingUp && (
          <div className="alert alert-warn" role="status">
            Free demo server is waking up, this can take up to a minute.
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
          <ComplaintScreen billId={bill.bill_id} onBack={() => setScreen("results")} />
        )}
      </main>

      <footer className="app-footer">
        BillGuard checks bills against official reference prices. It is not legal advice.
      </footer>
    </div>
  );
}
