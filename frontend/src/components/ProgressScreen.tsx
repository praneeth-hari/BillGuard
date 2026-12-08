import { useEffect, useState } from "react";
import { useT } from "../i18n";
import { shortBillId } from "../lib/billId";
import type { BillStatus } from "../types";
import { ReportHeader } from "./ReportHeader";
import { ScoreRing } from "./ScoreRing";

interface ProgressScreenProps {
  billId: string;
  status: BillStatus;
  error: string | null;
  onRetry: () => void;
}

const STAGE_KEYS: BillStatus[] = [
  "uploaded",
  "ocr",
  "extracting",
  "matching",
  "checking",
  "done",
];

function stageIndex(status: BillStatus): number {
  if (status === "queued") return 0;
  const idx = STAGE_KEYS.indexOf(status);
  return idx === -1 ? 0 : idx;
}

export function ProgressScreen({ billId, status, error, onRetry }: ProgressScreenProps) {
  const { t } = useT();
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const currentIdx = stageIndex(status);

  const stages: { key: BillStatus; label: string }[] = [
    { key: "uploaded", label: t.stageUploaded },
    { key: "ocr", label: t.stageOcr },
    { key: "extracting", label: t.stageExtracting },
    { key: "matching", label: t.stageMatching },
    { key: "checking", label: t.stageChecking },
    { key: "done", label: t.stageDone },
  ];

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
      <ReportHeader title={t.reportTitle} subtitle={`${t.checkingBillPrefix}${shortBillId(billId)}`} />

      <div className="sheet-body">
        {status === "failed" ? (
          <div className="notice notice-high" role="alert">
            <p id="progress-heading">
              <strong>{t.checkFailedLabel}</strong> {error ?? t.checkFailedFallback}
            </p>
            <button type="button" className="btn btn-indigo" onClick={onRetry}>
              {t.uploadAnotherBill}
            </button>
          </div>
        ) : (
          <>
            <div className="progress-hero">
              <ScoreRing
                value={Math.min(currentIdx, stages.length - 1)}
                total={stages.length - 1}
                label={t.stageLabel}
                animate={false}
              />
              <p className="progress-wait-note">{t.waitNote}</p>
            </div>

            <div id="progress-heading" className="progress-meta" aria-live="polite">
              <span>
                {t.stageLabel} <strong>{stages[currentIdx]?.label ?? status}</strong>
              </span>
              <span className="tabular">
                {t.elapsedLabel} {elapsedSeconds}s
              </span>
            </div>

            {elapsedSeconds > 30 && (
              <div className="notice notice-warn" role="status">
                {t.longWaitNotice}
              </div>
            )}

            <ol className="stage-checklist">
              {stages.map((stage, idx) => {
                const isDone = idx < currentIdx || status === "done";
                const isCurrent = idx === currentIdx && status !== "done";
                const stateLabel = isDone ? t.stateDone : isCurrent ? t.stateWorking : t.statePending;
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
