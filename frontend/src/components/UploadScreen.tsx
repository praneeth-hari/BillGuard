import { useRef, useState } from "react";
import type { DragEvent } from "react";
import { ReportHeader } from "./ReportHeader";

interface UploadScreenProps {
  onUpload: (file: File) => Promise<void>;
  isSubmitting: boolean;
  error: string | null;
}

export function UploadScreen({ onUpload, isSubmitting, error }: UploadScreenProps) {
  const [localError, setLocalError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const cameraInputRef = useRef<HTMLInputElement | null>(null);

  async function processFile(file: File | null) {
    if (!file) return;
    setLocalError(null);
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
    try {
      const res = await fetch("/sample-bill.png");
      if (!res.ok) {
        throw new Error("Could not load bundled sample bill.");
      }
      const blob = await res.blob();
      const file = new File([blob], "sample-bill.png", { type: "image/png" });
      await onUpload(file);
    } catch (err: unknown) {
      setLocalError(err instanceof Error ? err.message : "Could not load sample bill.");
    }
  }

  const displayError = localError ?? error;

  return (
    <section className="report-sheet" aria-labelledby="upload-heading">
      <ReportHeader title="Check a medicine bill" />

      <div className="sheet-body">
        <p id="upload-heading" className="upload-lead">
          Upload a pharmacy or hospital bill to compare medicine prices against printed MRP and
          official government limits.
        </p>

        <div
          className={`drop-zone ${isDragging ? "drop-zone-active" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setIsDragging(true);
          }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
        >
          <p className="drop-zone-text">
            Drop a bill photo or PDF here (JPEG, PNG, PDF, max 10 MB)
          </p>

          <input
            ref={fileInputRef}
            id="bill-file"
            className="sr-only"
            type="file"
            accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf"
            onChange={(e) => void processFile(e.target.files?.[0] ?? null)}
          />
          <input
            ref={cameraInputRef}
            id="bill-camera"
            className="sr-only"
            type="file"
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
              Take photo
            </button>
            <button
              type="button"
              className="btn btn-outline"
              disabled={isSubmitting}
              onClick={() => fileInputRef.current?.click()}
            >
              {isSubmitting ? "Uploading…" : "Upload PDF or image"}
            </button>
          </div>

          <div className="sample-link-wrap">
            <button
              type="button"
              className="btn-link"
              disabled={isSubmitting}
              onClick={handleSampleBill}
            >
              Try a sample bill
            </button>
          </div>
        </div>

        {displayError && (
          <div className="notice notice-high" role="alert">
            {displayError}
          </div>
        )}

        <p className="privacy-line" role="note">
          Uploaded files are automatically deleted after 24 hours. BillGuard never sends
          complaints for you.
        </p>
      </div>
    </section>
  );
}
