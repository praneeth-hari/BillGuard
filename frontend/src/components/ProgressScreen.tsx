import { useEffect, useState } from "react";
import type { BillStatus } from "../types";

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
  { key: "done", label: "Audit complete" },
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
    <section className="card" aria-labelledby="progress-heading">
      <h2 id="progress-heading">Auditing Bill #{billId}</h2>

      {status === "failed" ? (
        <div className="alert alert-error" role="alert">
          <p>
            <span aria-hidden="true">✕</span> <strong>Audit failed:</strong>{" "}
            {error ?? "We could not process this bill file."}
          </p>
          <button type="button" className="btn btn-primary" onClick={onRetry}>
            Upload another bill
          </button>
        </div>
      ) : (
        <>
          <p className="muted" aria-live="polite">
            Current stage: <strong>{STAGES[currentIdx]?.label ?? status}</strong> · Elapsed:{" "}
            <strong>{elapsedSeconds}s</strong>
          </p>
          {elapsedSeconds > 30 && (
            <div className="privacy-box" role="status">
              Still working — reading your bill and checking it against over 250,000 medicines can
              take up to a minute.
            </div>
          )}
          <ol className="stage-list">
            {STAGES.map((stage, idx) => {
              const isDone = idx < currentIdx || status === "done";
              const isCurrent = idx === currentIdx && status !== "done";
              return (
                <li
                  key={stage.key}
                  className={`stage-item ${isDone ? "stage-done" : ""} ${
                    isCurrent ? "stage-current" : ""
                  }`}
                >
                  <span className="stage-icon" aria-hidden="true">
                    {isDone ? "✓" : isCurrent ? "●" : "○"}
                  </span>
                  <span>
                    {stage.label}{" "}
                    <span className="sr-only">
                      {isDone ? "(completed)" : isCurrent ? "(in progress)" : "(pending)"}
                    </span>
                  </span>
                </li>
              );
            })}
          </ol>
        </>
      )}
    </section>
  );
}
