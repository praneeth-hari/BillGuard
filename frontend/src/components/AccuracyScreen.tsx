import accuracy from "../data/accuracy.json";
import { useT } from "../i18n";
import { ReportHeader } from "./ReportHeader";
import { ScoreRing } from "./ScoreRing";

interface AccuracyScreenProps {
  onBack: () => void;
}

function pct(correct: number, total: number): string {
  return total === 0 ? "–" : `${((correct / total) * 100).toFixed(1)}%`;
}

function ratio(value: number): string {
  return value.toFixed(3);
}

export function AccuracyScreen({ onBack }: AccuracyScreenProps) {
  const { t } = useT();

  const qualityLabel: Record<string, string> = {
    clean: t.accuracyQualityClean,
    phone_photo: t.accuracyQualityPhone,
    poor_scan: t.accuracyQualityPoor,
  };
  const checkLabel: Record<string, string> = {
    above_mrp: t.checkAboveMrp,
    arithmetic: t.checkArithmetic,
    ceiling_price: t.checkCeilingPrice,
  };

  return (
    <section className="report-sheet" aria-labelledby="accuracy-heading">
      <ReportHeader title={t.reportTitle} subtitle={`${t.accuracyUpdated} ${accuracy.generated_on}`} />
      <div className="sheet-body accuracy-page">
        <div className="complaint-bar">
          <h2 id="accuracy-heading">{t.accuracyTitle}</h2>
          <button type="button" className="btn btn-outline" onClick={onBack}>
            {t.accuracyBack}
          </button>
        </div>
        <p>{t.accuracyIntro}</p>

        <div className="hero-card accuracy-hero">
          <ScoreRing
            value={accuracy.extraction.correct}
            total={accuracy.extraction.total}
            label={t.accuracyReadHeading}
          />
          <div className="summary-main">
            <div className="summary-label">{t.accuracyOverall}</div>
            <div className="summary-value summary-value-within tabular">
              {pct(accuracy.extraction.correct, accuracy.extraction.total)}
            </div>
            <p className="summary-generic">
              {t.accuracyFalseAlarms}: {accuracy.safety.clean_bill_false_alarm_bills} /{" "}
              {accuracy.safety.clean_bills}
            </p>
          </div>
        </div>

        <dl className="accuracy-stats">
          <div>
            <dt>{t.accuracyBillsTested}</dt>
            <dd className="tabular">{accuracy.bills_evaluated}</dd>
          </div>
          <div>
            <dt>{t.accuracyFalseAlarms}</dt>
            <dd className="tabular">
              {accuracy.safety.clean_bill_false_alarm_bills} / {accuracy.safety.clean_bills}
            </dd>
          </div>
          <div>
            <dt>{t.accuracyPrecision}</dt>
            <dd className="tabular">{ratio(accuracy.overall.precision)}</dd>
          </div>
          <div>
            <dt>{t.accuracyRecall}</dt>
            <dd className="tabular">{ratio(accuracy.overall.recall)}</dd>
          </div>
        </dl>

        <h3>{t.accuracyReadHeading}</h3>
        <table className="accuracy-table">
          <tbody>
            {accuracy.extraction.by_quality.map((row) => (
              <tr key={row.key}>
                <th scope="row">{qualityLabel[row.key] ?? row.key}</th>
                <td className="tabular">
                  {row.correct} / {row.total}
                </td>
                <td className="tabular">{pct(row.correct, row.total)}</td>
              </tr>
            ))}
            <tr className="accuracy-total">
              <th scope="row">{t.accuracyOverall}</th>
              <td className="tabular">
                {accuracy.extraction.correct} / {accuracy.extraction.total}
              </td>
              <td className="tabular">{pct(accuracy.extraction.correct, accuracy.extraction.total)}</td>
            </tr>
          </tbody>
        </table>

        <h3>{t.accuracyFlagsHeading}</h3>
        <table className="accuracy-table">
          <thead>
            <tr>
              <th scope="col">{t.accuracyCheckCol}</th>
              <th scope="col">{t.accuracyPrecision}</th>
              <th scope="col">{t.accuracyRecall}</th>
            </tr>
          </thead>
          <tbody>
            {accuracy.checks.map((row) => (
              <tr key={row.check}>
                <th scope="row">{checkLabel[row.check] ?? row.check}</th>
                <td className="tabular">{ratio(row.precision)}</td>
                <td className="tabular">{ratio(row.recall)}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <h3>{t.accuracyLimitsHeading}</h3>
        <ul className="accuracy-limits">
          <li>{t.accuracyLimit1}</li>
          <li>{t.accuracyLimit2}</li>
          <li>{t.accuracyLimit3}</li>
          <li>{t.accuracyLimit4}</li>
        </ul>
      </div>
    </section>
  );
}
