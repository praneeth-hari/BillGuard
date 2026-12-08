import { useEffect, useState } from "react";
import { generateComplaint } from "../api";
import { useT } from "../i18n";
import { shortBillId } from "../lib/billId";
import type { BillFlag, ComplaintLanguage, ComplaintTone } from "../types";
import { ReportHeader } from "./ReportHeader";
import { WhereToSend } from "./WhereToSend";

interface ComplaintScreenProps {
  billId: string;
  flags?: BillFlag[];
  onBack: () => void;
}

const LANGUAGES: { code: ComplaintLanguage; label: string }[] = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
  { code: "te", label: "తెలుగు" },
];

export function ComplaintScreen({ billId, flags = [], onBack }: ComplaintScreenProps) {
  const { lang: uiLang, t } = useT();
  const [language, setLanguage] = useState<ComplaintLanguage>(uiLang);
  const [tone, setTone] = useState<ComplaintTone>("polite");
  const [body, setBody] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);

  useEffect(() => {
    setLanguage(uiLang);
  }, [uiLang]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    setCopied(false);

    generateComplaint(billId, language, tone)
      .then((res) => {
        if (active) setBody(res.body);
      })
      .catch((err: unknown) => {
        if (active) {
          setError(err instanceof Error ? err.message : t.complaintFailed);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [billId, language, tone, t.complaintFailed]);

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(body);
      setCopied(true);
    } catch {
      setError(t.copyError);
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
      <ReportHeader title={t.reportTitle} subtitle={`${t.complaintSubtitlePrefix}${shortBillId(billId)}`} />

      <div className="sheet-body">
        <div className="complaint-bar">
          <h2 id="complaint-heading">{t.complaintHeading}</h2>
          <button type="button" className="btn btn-outline" onClick={onBack}>
            {t.backToReport}
          </button>
        </div>

        <p className="privacy-line" role="note">
          {t.complaintPrivacyNote}
        </p>

        <div className="lang-tabs" role="group" aria-label={t.draftLanguageLabel}>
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

        <div className="lang-tabs" role="group" aria-label={t.toneLabel}>
          {(["polite", "firm"] as const).map((option) => (
            <button
              key={option}
              type="button"
              className={`lang-tab ${tone === option ? "lang-tab-active" : ""}`}
              aria-pressed={tone === option}
              onClick={() => setTone(option)}
            >
              {option === "polite" ? t.tonePolite : t.toneFirm}
            </button>
          ))}
        </div>
        <p className="where-note">{t.toneHelp}</p>

        {error && (
          <div className="notice notice-high" role="alert">
            {error}
          </div>
        )}

        <div className="complaint-paper" aria-busy={loading}>
          {loading ? (
            <p className="complaint-loading">{t.generatingDraft}</p>
          ) : (
            <pre className="complaint-body">{body}</pre>
          )}
        </div>

        <div className="complaint-actions">
          <button type="button" className="btn btn-indigo" disabled={!body || loading} onClick={handleCopy}>
            {copied ? t.copied : t.copyText}
          </button>
          <button
            type="button"
            className="btn btn-outline"
            disabled={!body || loading}
            onClick={handleDownload}
          >
            {t.downloadTxt}
          </button>
        </div>

        <WhereToSend flags={flags} />
      </div>
    </section>
  );
}
