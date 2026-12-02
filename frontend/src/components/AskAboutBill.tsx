import { useState } from "react";
import { formatMoneyInr, useT } from "../i18n";
import type { BillResult } from "../types";

interface AskAboutBillProps {
  bill: BillResult;
  genericSavingTotal: number;
}

type Question = "why" | "refund" | "unchecked" | "save" | "next" | "privacy";

const QUESTIONS: Question[] = ["why", "refund", "unchecked", "save", "next", "privacy"];

/**
 * Fixed questions answered from the report itself. There is no free text and no AI model,
 * so every answer can only repeat what the checks already found.
 */
export function AskAboutBill({ bill, genericSavingTotal }: AskAboutBillProps) {
  const { t } = useT();
  const [asked, setAsked] = useState<Question | null>(null);

  const nameById = new Map(bill.line_items.map((item) => [item.id, item.name]));
  const nameOf = (lineItemId: number | null): string =>
    (lineItemId !== null ? nameById.get(lineItemId) : undefined) ?? t.billTotalFallback;

  const label: Record<Question, string> = {
    why: t.askQWhy,
    refund: t.askQRefund,
    unchecked: t.askQUnchecked,
    save: t.askQSave,
    next: t.askQNext,
    privacy: t.askQPrivacy,
  };

  function renderAnswer(question: Question) {
    switch (question) {
      case "why": {
        const flagged = bill.flags.filter(
          (f) => f.severity === "overcharge" || f.severity === "review",
        );
        if (flagged.length === 0) return <p>{t.askNoneFlagged}</p>;
        return (
          <ul>
            {flagged.map((f) => (
              <li key={f.id}>
                <strong>{nameOf(f.line_item_id)}</strong> — {f.display?.summary ?? f.message}
              </li>
            ))}
          </ul>
        );
      }
      case "refund": {
        const total = Number(bill.total_possible_overcharge ?? 0);
        if (!(total > 0)) return <p>{t.askNoRefund}</p>;
        return (
          <p>
            {t.askRefundLead} <strong>{formatMoneyInr(total)}</strong>. {t.askRefundNote}
          </p>
        );
      }
      case "unchecked": {
        const names = Array.from(
          new Set(
            bill.flags
              .filter((f) => f.severity === "couldnt_verify")
              .map((f) => nameOf(f.line_item_id)),
          ),
        );
        if (names.length === 0) return <p>{t.askNoneUnchecked}</p>;
        return (
          <ul>
            {names.map((name) => (
              <li key={name}>{name}</li>
            ))}
          </ul>
        );
      }
      case "save":
        if (!(genericSavingTotal > 0)) return <p>{t.askNoSaving}</p>;
        return (
          <p>
            {t.askSaveLead} <strong>{formatMoneyInr(genericSavingTotal)}</strong>. {t.askSaveNote}
          </p>
        );
      case "next":
        return <p>{t.askNextBody}</p>;
      case "privacy":
        return <p>{t.askPrivacyBody}</p>;
    }
  }

  return (
    <section className="ask-section no-print" aria-labelledby="ask-heading">
      <h2 id="ask-heading">{t.askHeading}</h2>
      <p className="ask-note">{t.askNote}</p>
      <div className="ask-chips" role="group" aria-label={t.askHeading}>
        {QUESTIONS.map((q) => (
          <button
            key={q}
            type="button"
            className={`btn btn-outline ask-chip ${asked === q ? "ask-chip-active" : ""}`}
            aria-pressed={asked === q}
            onClick={() => setAsked(asked === q ? null : q)}
          >
            {label[q]}
          </button>
        ))}
      </div>
      <div className="ask-answer" aria-live="polite">
        {asked !== null && renderAnswer(asked)}
      </div>
    </section>
  );
}
