import { useState } from "react";
import type { BillFlag, BillResult, LineItem } from "../types";

interface ResultsScreenProps {
  bill: BillResult;
  onDraftComplaint: () => void;
  onStartOver: () => void;
}

function formatMoney(value: string | null): string {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  const num = Number(value);
  if (Number.isNaN(num)) {
    return `₹${value}`;
  }
  return `₹${num.toFixed(2)}`;
}

function EvidencePanel({
  flag,
  lineItem,
}: {
  flag: BillFlag;
  lineItem: LineItem | undefined;
}) {
  const ev = flag.evidence ?? {};
  const entries = Object.entries(ev);

  return (
    <div className="evidence-panel" role="region" aria-label={`Evidence for ${flag.check}`}>
      <dl className="evidence-list">
        {lineItem && (
          <>
            <dt>Bill line</dt>
            <dd>{lineItem.raw_text || lineItem.name}</dd>
          </>
        )}
        <dt>Rule</dt>
        <dd>{flag.check}</dd>
        {flag.severity !== "couldnt_verify" && flag.amount !== null && (
          <>
            <dt>Flagged amount</dt>
            <dd>{formatMoney(flag.amount)}</dd>
          </>
        )}
        {entries.map(([key, val]) => (
          <div key={key} className="evidence-pair">
            <dt>{key.replace(/_/g, " ")}</dt>
            <dd>{typeof val === "object" && val !== null ? JSON.stringify(val) : String(val)}</dd>
          </div>
        ))}
      </dl>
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

  return (
    <article className="flag-card">
      <div className="flag-header">
        <span className={`badge ${badgeClass}`}>
          <span aria-hidden="true">{badgeIcon}</span> {badgeText}
        </span>
        <span className="flag-check">{flag.check}</span>
      </div>

      <h4 className="flag-title">{title}</h4>
      <p className="flag-message">{flag.message}</p>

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

  const staleCeilingFlag = bill.flags.find(
    (f) =>
      f.check === "ceiling_price" &&
      (f.message.toLowerCase().includes("stale") ||
        f.message.toLowerCase().includes("old") ||
        f.evidence?.stale === true),
  );
  const staleEffectiveDate =
    typeof staleCeilingFlag?.evidence?.effective_date === "string"
      ? staleCeilingFlag.evidence.effective_date
      : null;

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
        </div>

        {staleCeilingFlag && (
          <div className="alert alert-warn" role="note">
            <span aria-hidden="true">⚠</span>{" "}
            <strong>Reference price date notice:</strong> The NPPA ceiling price list in use
            {staleEffectiveDate ? ` (effective ${staleEffectiveDate})` : ""} is older than 400 days
            relative to this bill, so ceiling-price checks are marked for manual review rather than
            flagged as overcharges.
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
