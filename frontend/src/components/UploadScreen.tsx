import { useRef, useState } from "react";
import type { DragEvent } from "react";
import { formatMoneyInr, useT } from "../i18n";
import { shortBillId } from "../lib/billId";
import { hoursUntilExpiry } from "../lib/billHistory";
import type { BillHistoryEntry } from "../lib/billHistory";
import { inspectImageFileQuality } from "../lib/imageQuality";
import type { ImageQualityResult } from "../lib/imageQuality";
import type { QueuedUpload } from "../lib/offlineQueue";
import { ReportHeader } from "./ReportHeader";

interface UploadScreenProps {
  onUpload: (file: File) => Promise<void>;
  isSubmitting: boolean;
  error: string | null;
  queuedUpload?: QueuedUpload | null;
  onRemoveQueued?: () => void;
  history?: BillHistoryEntry[];
  onOpenHistoryBill?: (billId: string) => void;
  onClearHistory?: () => void;
}

function formatHistoryDate(iso: string | null): string | null {
  if (!iso) return null;
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return parsed.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function UploadScreen({
  onUpload,
  isSubmitting,
  error,
  queuedUpload = null,
  onRemoveQueued,
  history = [],
  onOpenHistoryBill,
  onClearHistory,
}: UploadScreenProps) {
  const { t } = useT();
  const [localError, setLocalError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [qualityWarning, setQualityWarning] = useState<ImageQualityResult | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const cameraInputRef = useRef<HTMLInputElement | null>(null);

  async function processFile(file: File | null) {
    if (!file) return;
    setLocalError(null);
    setPendingFile(null);
    setQualityWarning(null);

    const quality = await inspectImageFileQuality(file);
    if (quality && quality.hasIssue) {
      setPendingFile(file);
      setQualityWarning(quality);
      return;
    }

    await onUpload(file);
  }

  function handleRetake() {
    setPendingFile(null);
    setQualityWarning(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
    if (cameraInputRef.current) cameraInputRef.current.value = "";
  }

  async function handleUseAnyway() {
    if (!pendingFile) return;
    const file = pendingFile;
    setPendingFile(null);
    setQualityWarning(null);
    await onUpload(file);
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setIsDragging(false);
    const dropped = e.dataTransfer.files?.[0] ?? null;
    void processFile(dropped);
  }

  async function handleSampleBill() {
    setLocalError(null);
    setPendingFile(null);
    setQualityWarning(null);
    try {
      const res = await fetch("/sample-bill.png");
      if (!res.ok) {
        throw new Error(t.sampleBillError);
      }
      const blob = await res.blob();
      const file = new File([blob], "sample-bill.png", { type: "image/png" });
      await onUpload(file);
    } catch (err: unknown) {
      setLocalError(err instanceof Error ? err.message : t.sampleBillError);
    }
  }

  const displayError = localError ?? error;

  const qualityIssues: string[] = [];
  if (qualityWarning) {
    if (qualityWarning.tooSmall) qualityIssues.push(t.qualityTooSmall);
    if (qualityWarning.tooDark) qualityIssues.push(t.qualityTooDark);
    if (qualityWarning.tooBright) qualityIssues.push(t.qualityTooBright);
    if (qualityWarning.blurry) qualityIssues.push(t.qualityBlurry);
  }

  return (
    <section className="report-sheet" aria-labelledby="upload-heading">
      <ReportHeader title={t.uploadHeading} />

      <div className="sheet-body">
        <p id="upload-heading" className="upload-lead">
          {t.uploadLead}
        </p>

        <ul className="photo-tips" aria-label={t.tipsHeading}>
          <li className="photo-tip">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <rect x="3" y="6" width="18" height="12" rx="2" />
              <line x1="7" y1="12" x2="17" y2="12" />
            </svg>
            <span>{t.tipFlat}</span>
          </li>
          <li className="photo-tip">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <circle cx="12" cy="12" r="4" />
              <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
            </svg>
            <span>{t.tipLight}</span>
          </li>
          <li className="photo-tip">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M4 8V4h4M20 8V4h-4M4 16v4h4M20 16v4h-4" />
            </svg>
            <span>{t.tipEdges}</span>
          </li>
        </ul>

        <ul className="source-chips" aria-label={t.chipsLabel}>
          {[t.chipNppa, t.chipJan, t.chipMrp].map((chip) => (
            <li key={chip} className="source-chip">
              {chip}
            </li>
          ))}
        </ul>

        <div
          className={`drop-zone ${isDragging ? "drop-zone-active" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
        >
          <p className="drop-zone-text">{t.dropZoneText}</p>

          <input
            ref={fileInputRef}
            id="bill-file"
            className="sr-only"
            type="file"
            aria-label={t.uploadFile}
            accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf"
            onChange={(e) => void processFile(e.target.files?.[0] ?? null)}
          />
          <input
            ref={cameraInputRef}
            id="bill-camera"
            className="sr-only"
            type="file"
            aria-label={t.takePhoto}
            accept="image/*"
            capture="environment"
            onChange={(e) => void processFile(e.target.files?.[0] ?? null)}
          />

          <div className="upload-actions">
            <button
              type="button"
              className="btn btn-indigo"
              disabled={isSubmitting}
              onClick={() => cameraInputRef.current?.click()}
            >
              {t.takePhoto}
            </button>
            <button
              type="button"
              className="btn btn-outline"
              disabled={isSubmitting}
              onClick={() => fileInputRef.current?.click()}
            >
              {isSubmitting ? t.uploading : t.uploadFile}
            </button>
          </div>

          <button
            type="button"
            className="sample-link"
            disabled={isSubmitting}
            onClick={() => void handleSampleBill()}
          >
            {t.trySampleBill}
          </button>
        </div>

        {queuedUpload && (
          <div className="notice notice-warn offline-queue-notice" role="status">
            <div className="offline-queue-text">
              <p className="offline-queue-msg">{t.offlineSavedMessage}</p>
              <p className="offline-queue-file">{queuedUpload.name}</p>
            </div>
            {onRemoveQueued && (
              <button type="button" className="btn btn-outline" onClick={onRemoveQueued}>
                {t.offlineRemoveButton}
              </button>
            )}
          </div>
        )}

        {qualityWarning && pendingFile && (
          <div className="notice notice-warn quality-notice" role="alert">
            <p className="quality-notice-title">
              <strong>{t.qualityNoticeTitle}</strong>
            </p>
            <ul className="quality-notice-list">
              {qualityIssues.map((issue) => (
                <li key={issue}>{issue}</li>
              ))}
            </ul>
            <div className="quality-notice-actions">
              <button type="button" className="btn btn-outline" onClick={handleRetake}>
                {t.qualityRetake}
              </button>
              <button
                type="button"
                className="btn btn-indigo"
                disabled={isSubmitting}
                onClick={() => void handleUseAnyway()}
              >
                {t.qualityUseAnyway}
              </button>
            </div>
          </div>
        )}

        {displayError && (
          <div className="notice notice-high" role="alert">
            {displayError}
          </div>
        )}

        <aside className="privacy-card" aria-label={t.privacyCardTitle}>
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
            <rect x="5" y="11" width="14" height="9" rx="2" />
            <path d="M8 11V8a4 4 0 0 1 8 0v3" />
          </svg>
          <div>
            <strong className="privacy-card-title">{t.privacyCardTitle}</strong>
            <p className="privacy-card-body">{t.privacyCardBody}</p>
            <p className="privacy-line">{t.privacyLine}</p>
          </div>
        </aside>

        {history.length > 0 && (
          <section className="recent-bills" aria-labelledby="recent-bills-heading">
            <div className="recent-bills-head">
              <h2 id="recent-bills-heading">{t.recentBillsHeading}</h2>
              {onClearHistory && (
                <button type="button" className="btn btn-ghost" onClick={onClearHistory}>
                  {t.clearHistoryButton}
                </button>
              )}
            </div>
            <ul className="recent-bills-list">
              {history.map((item) => {
                const title = item.shop_name || `${t.billNumberPrefix}${shortBillId(item.bill_id)}`;
                const dateText = formatHistoryDate(item.bill_date ?? item.checked_at);
                const overchargeNum = Number(item.total_possible_overcharge ?? 0);
                const overchargeText =
                  overchargeNum > 0
                    ? formatMoneyInr(item.total_possible_overcharge)
                    : t.noOverchargeFound;
                const hours = hoursUntilExpiry(item.checked_at);
                const expiresText = t.expiresInHours.replace("{hours}", String(hours));

                return (
                  <li key={item.bill_id} className="recent-bill-item">
                    <button
                      type="button"
                      className="recent-bill-btn"
                      onClick={() => onOpenHistoryBill?.(item.bill_id)}
                    >
                      <span className="recent-bill-main">
                        <span className="recent-bill-title">{title}</span>
                        {dateText && <span className="recent-bill-date">{dateText}</span>}
                      </span>
                      <span className="recent-bill-right">
                        <span
                          className={`recent-bill-amount tabular ${
                            overchargeNum > 0 ? "paid-high" : "summary-value-within"
                          }`}
                        >
                          {overchargeText}
                        </span>
                        <span className="recent-bill-expiry">
                          <svg className="expiry-ring" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
                            <circle cx="12" cy="12" r="9" className="expiry-ring-track" />
                            <circle
                              cx="12"
                              cy="12"
                              r="9"
                              className="expiry-ring-fill"
                              strokeDasharray={`${(Math.max(0, Math.min(24, hours)) / 24) * 56.55} 56.55`}
                              transform="rotate(-90 12 12)"
                            />
                          </svg>
                          {expiresText}
                        </span>
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </section>
        )}
      </div>
    </section>
  );
}
