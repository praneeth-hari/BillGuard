import { useEffect, useState } from "react";
import { generateComplaint } from "../api";
import type { ComplaintLanguage } from "../types";

interface ComplaintScreenProps {
  billId: number;
  onBack: () => void;
}

const LANGUAGES: { code: ComplaintLanguage; label: string }[] = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी (Hindi)" },
  { code: "te", label: "తెలుగు (Telugu)" },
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
        if (active) {
          setBody(res.body);
        }
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Failed to generate complaint draft.");
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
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
    <section className="card" aria-labelledby="complaint-heading">
      <div className="complaint-top">
        <h2 id="complaint-heading">Complaint Draft</h2>
        <button type="button" className="btn btn-secondary btn-small" onClick={onBack}>
          Back to results
        </button>
      </div>

      <div className="privacy-box" role="note">
        <strong>You stay in control:</strong> BillGuard never sends this for you. Review, edit,
        copy, or download and send it yourself.
      </div>

      <fieldset className="lang-fieldset">
        <legend>Choose draft language</legend>
        <div className="lang-buttons">
          {LANGUAGES.map((lang) => (
            <button
              key={lang.code}
              type="button"
              className={`btn ${language === lang.code ? "btn-primary" : "btn-secondary"}`}
              aria-pressed={language === lang.code}
              onClick={() => setLanguage(lang.code)}
            >
              {lang.label}
            </button>
          ))}
        </div>
      </fieldset>

      {error && (
        <div className="alert alert-error" role="alert">
          <span aria-hidden="true">✕</span> {error}
        </div>
      )}

      <div className="field">
        <label htmlFor="complaint-textarea" className="field-label">
          Editable complaint letter
        </label>
        <textarea
          id="complaint-textarea"
          rows={14}
          value={loading ? "Generating draft…" : body}
          disabled={loading}
          onChange={(e) => {
            setBody(e.target.value);
            setCopied(false);
          }}
        />
      </div>

      <div className="actions-row">
        <button
          type="button"
          className="btn btn-primary"
          disabled={loading || !body}
          onClick={handleCopy}
        >
          {copied ? "Copied!" : "Copy draft"}
        </button>
        <button
          type="button"
          className="btn btn-secondary"
          disabled={loading || !body}
          onClick={handleDownload}
        >
          Download .txt
        </button>
      </div>
    </section>
  );
}
