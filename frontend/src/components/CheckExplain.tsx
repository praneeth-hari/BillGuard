import { useT } from "../i18n";
import type { BillFlag } from "../types";

interface CheckExplainProps {
  flag: BillFlag;
}

/** A plain-language "what does this mean" note for one flag, written from fixed text only. */
export function CheckExplain({ flag }: CheckExplainProps) {
  const { t } = useT();

  let meaning: string | null = null;
  let todo: string | null = null;

  if (flag.severity === "couldnt_verify") {
    meaning = t.explainUnverified;
    todo = t.explainUnverifiedTodo;
  } else {
    switch (flag.check) {
      case "above_mrp":
        meaning = t.explainAboveMrp;
        todo = t.explainAboveMrpTodo;
        break;
      case "ceiling_price":
        meaning = flag.severity === "review" ? t.explainCeilingPriceReview : t.explainCeilingPrice;
        todo = t.explainCeilingTodo;
        break;
      case "arithmetic":
        meaning = t.explainArithmetic;
        todo = t.explainArithmeticTodo;
        break;
      case "duplicate":
        meaning = t.explainDuplicate;
        todo = t.explainDuplicateTodo;
        break;
      case "generic_saving":
        meaning = t.explainGenericSaving;
        todo = t.explainGenericTodo;
        break;
      case "expiry":
        meaning = t.explainExpiry;
        todo = t.explainExpiryTodo;
        break;
      default:
        return null;
    }
  }

  return (
    <details className="explain no-print">
      <summary>{t.explainToggle}</summary>
      <p>{meaning}</p>
      <p>
        <strong>{t.explainWhatToDo}</strong> {todo}
      </p>
    </details>
  );
}
