import { useState } from "react";
import type { FormEvent } from "react";

interface UploadScreenProps {
  onUpload: (file: File) => Promise<void>;
  isSubmitting: boolean;
  error: string | null;
}

export function UploadScreen({ onUpload, isSubmitting, error }: UploadScreenProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!selectedFile) {
      setLocalError("Please choose a bill photo (JPEG/PNG) or PDF first.");
      return;
    }
    setLocalError(null);
    await onUpload(selectedFile);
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
    <section className="card" aria-labelledby="upload-heading">
      <h2 id="upload-heading">Upload a hospital or pharmacy bill</h2>
      <p className="muted">
        Check medicine prices against printed MRP and official NPPA ceiling prices.
      </p>

      <div className="privacy-box" role="note">
        <strong>Privacy by default:</strong> Uploaded files are automatically deleted after 24
        hours. BillGuard never sends complaints without you.
      </div>

      <form onSubmit={handleSubmit} className="upload-form">
        <div className="field">
          <label htmlFor="bill-file" className="field-label">
            Choose bill image or PDF (JPEG, PNG, PDF, max 10 MB)
          </label>
          <input
            id="bill-file"
            type="file"
            accept=".jpg,.jpeg,.png,.pdf,image/jpeg,image/png,application/pdf"
            onChange={(e) => {
              setSelectedFile(e.target.files?.[0] ?? null);
              setLocalError(null);
            }}
          />
        </div>

        <div className="field">
          <label htmlFor="bill-camera" className="field-label">
            Or take a photo with your camera
          </label>
          <input
            id="bill-camera"
            type="file"
            accept="image/*"
            capture="environment"
            onChange={(e) => {
              setSelectedFile(e.target.files?.[0] ?? null);
              setLocalError(null);
            }}
          />
        </div>

        {selectedFile && (
          <p className="selected-file">
            Selected: <strong>{selectedFile.name}</strong>
          </p>
        )}

        {displayError && (
          <div className="alert alert-error" role="alert">
            <span aria-hidden="true">✕</span> {displayError}
          </div>
        )}

        <div className="actions-row">
          <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
            {isSubmitting ? "Uploading…" : "Audit bill"}
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            disabled={isSubmitting}
            onClick={handleSampleBill}
          >
            Try a sample bill
          </button>
        </div>
      </form>
    </section>
  );
}
