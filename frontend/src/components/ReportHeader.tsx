import { useT } from "../i18n";
import type { Lang } from "../i18n";
import { TextSizeToggle } from "./TextSizeToggle";

interface ReportHeaderProps {
  title: string;
  subtitle?: string | null;
  checkedDate?: string | null;
  itemsCount?: number | null;
}

const LANG_OPTIONS: { code: Lang; label: string }[] = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी" },
  { code: "te", label: "తెలుగు" },
];

export function ReportHeader({
  title,
  subtitle,
  checkedDate,
  itemsCount,
}: ReportHeaderProps) {
  const { lang, setLang, t } = useT();

  return (
    <header className="report-header">
      <div className="report-header-left">
        <h1>{title}</h1>
        {subtitle && <p className="report-header-sub">{subtitle}</p>}
      </div>
      <div className="report-header-meta">
        <div className="header-lang-switch" role="group" aria-label={t.langSwitchLabel}>
          {LANG_OPTIONS.map((opt) => (
            <button
              key={opt.code}
              type="button"
              className={`header-lang-btn ${lang === opt.code ? "header-lang-btn-active" : ""}`}
              aria-pressed={lang === opt.code}
              onClick={() => setLang(opt.code)}
            >
              {opt.label}
            </button>
          ))}
        </div>
        <TextSizeToggle />
        {(checkedDate || (itemsCount !== undefined && itemsCount !== null)) && (
          <div className="report-header-right">
            {checkedDate && (
              <div>
                {t.checkedPrefix} {checkedDate}
              </div>
            )}
            {itemsCount !== undefined && itemsCount !== null && (
              <div>
                {itemsCount} {itemsCount === 1 ? t.itemSingular : t.itemPlural} {t.readSuffix}
              </div>
            )}
          </div>
        )}
      </div>
    </header>
  );
}
