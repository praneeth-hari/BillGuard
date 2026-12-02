import { useT } from "../i18n";
import type { BillFlag } from "../types";

interface WhereToSendProps {
  flags: BillFlag[];
}

const PRICE_CHECKS = new Set(["above_mrp", "ceiling_price", "arithmetic"]);

/** Which official channels fit this bill. Contact details are fixed and verified, never generated. */
export function WhereToSend({ flags }: WhereToSendProps) {
  const { t } = useT();
  const hasPriceIssue = flags.some(
    (f) => PRICE_CHECKS.has(f.check) && (f.severity === "overcharge" || f.severity === "review"),
  );
  const hasExpiredPack = flags.some((f) => f.check === "expiry" && f.severity === "review");

  return (
    <section className="where-to-send" aria-labelledby="where-heading">
      <h3 id="where-heading">{t.whereHeading}</h3>
      <ol className="where-list">
        <li>{t.whereBilling}</li>
        {hasPriceIssue && (
          <li>
            {t.whereNppa}{" "}
            <a href="tel:1800111255">1800-111-255</a>
            {" · "}
            <a href="mailto:monitoring-nppa@gov.in">monitoring-nppa@gov.in</a>
          </li>
        )}
        {hasExpiredPack && <li>{t.whereExpired}</li>}
        <li>
          {t.whereConsumer} <a href="tel:1915">1915</a>
          {" · "}
          <a href="https://wa.me/918800001915" rel="noopener noreferrer">
            WhatsApp 8800001915
          </a>
        </li>
        <li>{t.whereCommission}</li>
      </ol>
      <p className="where-note">{t.whereVerifyNote}</p>
    </section>
  );
}
