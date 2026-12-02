import { useEffect, useState } from "react";
import type { BillStatus } from "../types";
import { ReportHeader } from "./ReportHeader";

interface ProgressScreenProps {
  billId: number;
  status: BillStatus;
  error: string | null;
  onRetry: () => void;
}

const STAGES: { key: BillStatus; label: string }[] = [
  { key: "uploaded", label: "Uploaded" },
  { key: "ocr", label: "Reading bill (OCR)" },
  { key: "extracting", label: "Extracting line items" },
  { key: "matching", label: "Matching medicines" },
  { key: "checking", label: "Running price & arithmetic rules" },
  { key: "done", label: "Report ready" },
];

function stageIndex(status: BillStatus): number {
  if (status === "queued") return 0;
  const idx = STAGES.findIndex((s) => s.key === status);
  return idx === -1 ? 0 : idx;
}

export function ProgressScreen({ billId, status, error, onRetry }: ProgressScreenProps) {
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const currentIdx = stageIndex(status);

  useEffect(() => {
    if (status === "done" || status === "failed") {
      return;
    }
    const timer = window.setInterval(() => {
      setElapsedSeconds((prev) => prev + 1);
    }, 1000);
    return () => {
      window.clearInterval(timer);
    };
  }, [status]);

  return (
    <section className="report-sheet" aria-labelledby="progress-heading">
      <ReportHeader title="BillGuard price report" subtitle={`Checking Bill #${billId}`} />

      <div className="sheet-body">
        {status === "failed" ? (
          <div className="notice notice-high" role="alert">
            <p id="progress-heading">
              <strong>Check failed:</strong> {error ?? "We could not process this bill file."}
            </p>
            <button type="button" className="btn btn-indigo" onClick={onRetry}>
              Upload another bill
            </button>
          </div>
        ) : (
          <>
            <div id="progress-heading" className="progress-meta" aria-live="polite">
              <span>
                Stage: <strong>{STAGES[currentIdx]?.label ?? status}</strong>
              </span>
              <span className="tabular">Elapsed: {elapsedSeconds}s</span>
            </div>

            {elapsedSeconds > 30 && (
              <div className="notice notice-warn" role="status">
                Still working — reading your bill and checking it against over 250,000 medicines
                can take up to a minute.
              </div>
            )}

            <ol className="stage-checklist">
              {STAGES.map((stage, idx) => {
                const isDone = idx < currentIdx || status === "done";
                const isCurrent = idx === currentIdx && status !== "done";
                const stateLabel = isDone ? "Done" : isCurrent ? "Working" : "Pending";
                return (
                  <li
                    key={stage.key}
                    className={`checklist-row ${isDone ? "checklist-done" : ""} ${
                      isCurrent ? "checklist-current" : ""
                    }`}
                  >
                    <span className="checklist-label">{stage.label}</span>
                    <span className="checklist-state">{stateLabel}</span>
                  </li>
                );
              })}
            </ol>
          </>
        )}
      </div>
    </section>
  );
}
