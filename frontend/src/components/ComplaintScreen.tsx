import { useEffect, useState } from "react";
import { generateComplaint } from "../api";
import type { ComplaintLanguage } from "../types";
import { ReportHeader } from "./ReportHeader";

interface ComplaintScreenProps {
  billId: number;
  onBack: () => void;
}

const LANGUAGES: { code: ComplaintLanguage; label: string }[] = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
  { code: "te", label: "తెలుగు" },
];

export function ComplaintScreen({ billId, onBack }: ComplaintScreenProps) {
  const [language, setLanguage] = useState<ComplaintLanguage>("en");
  const [body, setBody] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    setCopied(false);

    generateComplaint(billId, language)
      .then((res) => {
        if (active) setBody(res.body);
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to generate complaint draft.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [billId, language]);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(body);
      setCopied(true);
    } catch {
      setError("Could not copy to clipboard in this browser.");
    }
  }

  function handleDownload() {
    const blob = new Blob([body], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `bill-${billId}-complaint-${language}.txt`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section className="report-sheet" aria-labelledby="complaint-heading">
      <ReportHeader title="BillGuard price report" subtitle={`Complaint draft · Bill #${billId}`} />

      <div className="sheet-body">
        <div className="complaint-bar">
          <h2 id="complaint-heading">Draft complaint letter</h2>
          <button type="button" className="btn btn-outline" onClick={onBack}>
            Back to report
          </button>
        </div>

        <p className="privacy-line" role="note">
          BillGuard drafts complaints for you and never sends them. Review and edit before sending.
        </p>

        <div className="lang-tabs" role="group" aria-label="Draft language">
          {LANGUAGES.map((lang) => (
            <button
              key={lang.code}
              type="button"
              className={`lang-tab ${language === lang.code ? "lang-tab-active" : ""}`}
              aria-pressed={language === lang.code}
              onClick={() => setLanguage(lang.code)}
            >
              {lang.label}
            </button>
          ))}
        </div>

        {error && (
          <div className="notice notice-high" role="alert">
            {error}
          </div>
        )}

        <div className="field">
          <label htmlFor="complaint-textarea" className="field-label">
            Editable complaint letter
          </label>
          <textarea
            id="complaint-textarea"
            className="letter-textarea"
            rows={14}
            value={loading ? "Generating draft…" : body}
            disabled={loading}
            onChange={(e) => {
              setBody(e.target.value);
              setCopied(false);
            }}
          />
        </div>

        <div className="summary-actions">
          <button
            type="button"
            className="btn btn-indigo"
            disabled={loading || !body}
            onClick={handleCopy}
          >
            {copied ? "Copied" : "Copy draft"}
          </button>
          <button
            type="button"
            className="btn btn-outline"
            disabled={loading || !body}
            onClick={handleDownload}
          >
            Download .txt
          </button>
        </div>
      </div>
    </section>
  );
}
