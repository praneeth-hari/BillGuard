import { useState } from "react";
import type { BillFlag, BillResult, LineItem } from "../types";

interface ResultsScreenProps {
  bill: BillResult;
  onDraftComplaint: () => void;
  onStartOver: () => void;
}

const FALLBACK_LABELS: Record<string, string> = {
  arithmetic: "Calculation error",
  above_mrp: "Charged above MRP",
  ceiling_price: "Above government ceiling price",
  duplicate: "Possible duplicate item",
  generic_saving: "Cheaper generic available",
};

const MONEY_KEYS = new Set([
  "unit_price",
  "mrp",
  "ceiling_price",
  "allowed_unit_price",
  "expected_amount",
  "billed_amount",
  "difference",
  "tolerance",
  "bill_total",
  "sum_of_line_amounts",
  "tax_total",
  "discount_total",
  "expected_total",
  "subtotal",
  "billed_unit_price",
  "generic_unit_price",
  "possible_saving",
]);

const COMPARED_LABELS: Record<string, string> = {
  mrp: "MRP",
  qty: "Qty",
  unit_price: "Unit price",
  ceiling_price: "Ceiling price",
  gst_rate: "GST rate",
};

function formatComparedLabel(key: string): string {
  if (COMPARED_LABELS[key]) return COMPARED_LABELS[key];
  const spaced = key.replace(/_/g, " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

function formatMoney(value: string | null | undefined): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const num = Number(value);
  if (Number.isNaN(num)) {
    return `₹${value}`;
  }
  return `₹${num.toFixed(2)}`;
}

function formatComparedValue(key: string, val: unknown): string {
  if (val === null || val === undefined) return "—";
  if (MONEY_KEYS.has(key)) {
    return formatMoney(String(val));
  }
  return String(val);
}

function getFlagTitle(flag: BillFlag): string {
  return flag.display?.title ?? FALLBACK_LABELS[flag.check] ?? flag.check;
}

function isStaleFlag(flag: BillFlag): boolean {
  if (flag.display?.stale) return true;
  const vc = flag.evidence?.values_compared as Record<string, unknown> | undefined;
  if (vc && typeof vc.age_days === "number" && typeof vc.max_age_days === "number") {
    return vc.age_days > vc.max_age_days;
  }
  return false;
}

function computeGenericSavingTotal(flags: BillFlag[]): number {
  let total = 0;
  for (const flag of flags) {
    if (flag.check !== "generic_saving") continue;
    const vc = flag.evidence?.values_compared as Record<string, unknown> | undefined;
    const raw = vc?.possible_saving ?? flag.amount;
    if (raw !== undefined && raw !== null) {
      const n = Number(raw);
      if (!Number.isNaN(n) && n > 0) {
        total += n;
      }
    }
  }
  return total;
}

function EvidencePanel({
  flag,
  lineItem,
}: {
  flag: BillFlag;
  lineItem: LineItem | undefined;
}) {
  const ev = flag.evidence ?? {};
  const vc =
    ev.values_compared && typeof ev.values_compared === "object"
      ? (ev.values_compared as Record<string, unknown>)
      : null;

  const billLineText =
    lineItem?.raw_text ||
    (typeof ev.bill_line_text === "string" ? ev.bill_line_text : "") ||
    lineItem?.name ||
    "Bill total";

  const title = getFlagTitle(flag);
  const summary = flag.display?.summary ?? flag.message;
  const reference = flag.display?.reference ?? "Reference check";
  const calculation =
    flag.display?.calculation ??
    (flag.severity === "couldnt_verify" || flag.severity === "review" || flag.amount === null
      ? "Not counted"
      : formatMoney(flag.amount));
  const amountText =
    flag.severity === "couldnt_verify" || flag.severity === "review"
      ? "Not counted"
      : (flag.display?.amount_text ??
        (flag.amount !== null ? formatMoney(flag.amount) : "Not counted"));
  const stale = isStaleFlag(flag);

  const comparedEntries =
    flag.display?.values_compared ??
    (vc
      ? Object.entries(vc).map(([key, val]) => ({
          key,
          label: formatComparedLabel(key),
          value: formatComparedValue(key, val),
        }))
      : []);

  return (
    <div className="evidence-panel" role="region" aria-label={`Evidence for ${title}`}>
      {stale && (
        <div className="alert alert-warn evidence-stale" role="note">
          <span aria-hidden="true">⚠</span> Reference price list is older than the allowed age
          limit, so this is flagged for manual verification only.
        </div>
      )}

      <dl className="evidence-list">
        <div className="evidence-pair">
          <dt>On your bill</dt>
          <dd>{billLineText}</dd>
        </div>
        <div className="evidence-pair">
          <dt>What we checked</dt>
          <dd>
            <strong>{title}</strong> — {summary}
          </dd>
        </div>
        <div className="evidence-pair">
          <dt>Reference</dt>
          <dd>{reference}</dd>
        </div>
        <div className="evidence-pair">
          <dt>Calculation</dt>
          <dd>{calculation}</dd>
        </div>
        <div className="evidence-pair">
          <dt>Amount</dt>
          <dd>{amountText}</dd>
        </div>
      </dl>

      {comparedEntries.length > 0 && (
        <div className="compared-values">
          <div className="compared-heading">Values compared</div>
          <dl className="evidence-list">
            {comparedEntries.map((entry) => (
              <div key={entry.key} className="evidence-pair">
                <dt>{entry.label}</dt>
                <dd>{entry.value}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}

      <div className="rule-id-line">Rule id: {flag.check}</div>
    </div>
  );
}

function FlagCard({
  flag,
  lineItem,
  badgeIcon,
  badgeText,
  badgeClass,
  hideAmount,
}: {
  flag: BillFlag;
  lineItem: LineItem | undefined;
  badgeIcon: string;
  badgeText: string;
  badgeClass: string;
  hideAmount?: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  const title = lineItem ? lineItem.name : "Bill total";
  const plainLabel = getFlagTitle(flag);
  const summary = flag.display?.summary ?? flag.message;

  return (
    <article className="flag-card">
      <div className="flag-header">
        <span className={`badge ${badgeClass}`}>
          <span aria-hidden="true">{badgeIcon}</span> {badgeText}
        </span>
        <span className="flag-check">{plainLabel}</span>
      </div>

      <h4 className="flag-title">{title}</h4>
      <p className="flag-message">{summary}</p>

      {!hideAmount && flag.amount !== null && (
        <p className="flag-amount">
          Amount: <strong>{formatMoney(flag.amount)}</strong>
        </p>
      )}
      {hideAmount && (
        <p className="flag-amount muted">No amount shown — item could not be verified.</p>
      )}

      <button
        type="button"
        className="btn btn-secondary btn-small"
        aria-expanded={expanded}
        onClick={() => setExpanded((prev) => !prev)}
      >
        {expanded ? "Hide evidence" : "View evidence"}
      </button>

      {expanded && <EvidencePanel flag={flag} lineItem={lineItem} />}
    </article>
  );
}

export function ResultsScreen({ bill, onDraftComplaint, onStartOver }: ResultsScreenProps) {
  const itemsById = new Map<number, LineItem>();
  for (const item of bill.line_items) {
    itemsById.set(item.id, item);
  }

  const overcharges = bill.flags.filter((f) => f.severity === "overcharge");
  const reviews = bill.flags.filter((f) => f.severity === "review" || f.severity === "info");
  const unverified = bill.flags.filter((f) => f.severity === "couldnt_verify");
  const genericFlags = bill.flags.filter((f) => f.check === "generic_saving");
  const genericSavingTotal = computeGenericSavingTotal(genericFlags);

  const staleCeilingFlag = bill.flags.find((f) => f.check === "ceiling_price" && isStaleFlag(f));
  const staleReference = staleCeilingFlag?.display?.reference;

  return (
    <div className="results-stack">
      <section className="card" aria-labelledby="summary-heading">
        <h2 id="summary-heading">Audit Summary — Bill #{bill.bill_id}</h2>
        <div className="summary-grid">
          <div className="summary-stat">
            <span className="stat-label">Total billed</span>
            <strong className="stat-value">{formatMoney(bill.total_billed)}</strong>
          </div>
          <div className="summary-stat stat-overcharge">
            <span className="stat-label">Possible overcharges</span>
            <strong className="stat-value">{formatMoney(bill.total_possible_overcharge)}</strong>
          </div>
          <div className="summary-stat">
            <span className="stat-label">Couldn&apos;t verify</span>
            <strong className="stat-value">{bill.couldnt_verify_count} items</strong>
          </div>
          {genericFlags.length > 0 && (
            <div className="summary-stat stat-saving">
              <span className="stat-label">Possible saving with generics</span>
              <strong className="stat-value">
                {genericSavingTotal > 0 ? formatMoney(genericSavingTotal.toFixed(2)) : `${genericFlags.length} item(s)`}
              </strong>
            </div>
          )}
        </div>

        {staleCeilingFlag && (
          <div className="alert alert-warn" role="note">
            <span aria-hidden="true">⚠</span>{" "}
            <strong>Reference price date notice:</strong>{" "}
            {staleReference
              ? `The ${staleReference} is older than 400 days relative to this bill`
              : "The NPPA ceiling price list in use is older than 400 days relative to this bill"}
            , so ceiling-price checks are marked for manual review rather than flagged as
            overcharges.
          </div>
        )}

        <div className="actions-row">
          <button type="button" className="btn btn-primary" onClick={onDraftComplaint}>
            Draft complaint
          </button>
          <button type="button" className="btn btn-secondary" onClick={onStartOver}>
            Check another bill
          </button>
        </div>
      </section>

      <section className="card" aria-labelledby="group-overcharge">
        <h3 id="group-overcharge">
          <span aria-hidden="true">⚠</span> Possible overcharges ({overcharges.length})
        </h3>
        {overcharges.length === 0 ? (
          <p className="muted">No overcharges detected in verified items.</p>
        ) : (
          <div className="flag-list">
            {overcharges.map((flag) => (
              <FlagCard
                key={flag.id}
                flag={flag}
                lineItem={flag.line_item_id ? itemsById.get(flag.line_item_id) : undefined}
                badgeIcon="⚠"
                badgeText="Possible overcharge"
                badgeClass="badge-overcharge"
              />
            ))}
          </div>
        )}
      </section>

      <section className="card" aria-labelledby="group-review">
        <h3 id="group-review">
          <span aria-hidden="true">🔎</span> Please review ({reviews.length})
        </h3>
        {reviews.length === 0 ? (
          <p className="muted">No items require manual review.</p>
        ) : (
          <div className="flag-list">
            {reviews.map((flag) => (
              <FlagCard
                key={flag.id}
                flag={flag}
                lineItem={flag.line_item_id ? itemsById.get(flag.line_item_id) : undefined}
                badgeIcon="🔎"
                badgeText={flag.severity === "info" ? "Generic info" : "Please review"}
                badgeClass="badge-review"
              />
            ))}
          </div>
        )}
      </section>

      <section className="card" aria-labelledby="group-unverified">
        <h3 id="group-unverified">
          <span aria-hidden="true">❓</span> Couldn&apos;t verify ({unverified.length})
        </h3>
        {unverified.length === 0 ? (
          <p className="muted">All extracted items were verified.</p>
        ) : (
          <div className="flag-list">
            {unverified.map((flag) => (
              <FlagCard
                key={flag.id}
                flag={flag}
                lineItem={flag.line_item_id ? itemsById.get(flag.line_item_id) : undefined}
                badgeIcon="❓"
                badgeText="Couldn't verify"
                badgeClass="badge-unverified"
                hideAmount
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
