import { Fragment, useState } from "react";
import type { KeyboardEvent } from "react";
import type { BillFlag, BillResult, LineItem } from "../types";
import { RangeBar } from "./RangeBar";
import { ReportHeader } from "./ReportHeader";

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

function formatMoney(value: string | number | null | undefined): string {
  if (value === null || value === undefined || value === "") return "—";
  const num = Number(value);
  if (Number.isNaN(num)) return `₹${value}`;
  return `₹${num.toFixed(2)}`;
}

function formatQty(value: string): string {
  const num = Number(value);
  if (Number.isNaN(num)) return value;
  return Number.isInteger(num) ? String(num) : String(num);
}

function formatDateLabel(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return parsed.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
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
      if (!Number.isNaN(n) && n > 0) total += n;
    }
  }
  return total;
}

function resolveLimitAndSource(
  item: LineItem,
  itemFlags: BillFlag[],
): { limit: number | null; sourceLine: string; unitLabel: string } {
  const overchargeFlag = itemFlags.find((f) => f.severity === "overcharge");
  const reviewFlag = itemFlags.find((f) => f.severity === "review");
  const unverifiedFlag = itemFlags.find((f) => f.severity === "couldnt_verify");
  const primary = overchargeFlag ?? reviewFlag ?? unverifiedFlag;

  let limit: number | null = item.mrp !== null ? Number(item.mrp) : null;
  const vc = (primary?.evidence?.values_compared ?? {}) as Record<string, unknown>;
  if (vc.allowed_unit_price !== undefined) {
    limit = Number(vc.allowed_unit_price);
  } else if (vc.mrp !== undefined) {
    limit = Number(vc.mrp);
  }

  let sourceLine = "Reference price unavailable";
  if (limit !== null && !Number.isNaN(limit)) {
    const refText = primary?.display?.reference ?? "MRP printed on bill";
    const shortRef = refText.toLowerCase().includes("nppa")
      ? `NPPA limit ₹${limit.toFixed(2)}`
      : refText.toLowerCase().includes("indian medicine")
        ? `Dataset MRP ₹${limit.toFixed(2)}`
        : `MRP ₹${limit.toFixed(2)}, printed on bill`;
    sourceLine = shortRef;
  } else if (primary?.display?.reference) {
    sourceLine = primary.display.reference;
  }

  return { limit, sourceLine, unitLabel: "unit" };
}

function FlagEvidenceBlock({
  flag,
  rawText,
}: {
  flag: BillFlag;
  rawText: string;
}) {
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
  const compared = flag.display?.values_compared ?? [];

  return (
    <div className="evidence-block">
      {isStaleFlag(flag) && (
        <div className="notice notice-warn" role="note">
          Reference price list is older than 400 days relative to this bill, so this item is marked
          for manual review.
        </div>
      )}
      <dl className="evidence-dl">
        <div className="evidence-pair">
          <dt>On your bill</dt>
          <dd>{rawText}</dd>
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
          <dd className="tabular">{calculation}</dd>
        </div>
        <div className="evidence-pair">
          <dt>Amount</dt>
          <dd className="tabular">{amountText}</dd>
        </div>
        {compared.map((entry) => (
          <div key={entry.key} className="evidence-pair">
            <dt>{entry.label}</dt>
            <dd className="tabular">{entry.value}</dd>
          </div>
        ))}
      </dl>
      <div className="rule-id-line">Rule id: {flag.check}</div>
    </div>
  );
}

export function ResultsScreen({ bill, onDraftComplaint, onStartOver }: ResultsScreenProps) {
  const [expandedRows, setExpandedRows] = useState<Record<string, boolean>>({});

  function toggleRow(key: string) {
    setExpandedRows((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  function handleRowKeyDown(e: KeyboardEvent, key: string) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      toggleRow(key);
    }
  }

  const flagsByItem = new Map<number, BillFlag[]>();
  const billLevelFlags: BillFlag[] = [];
  for (const flag of bill.flags) {
    if (flag.line_item_id === null) {
      billLevelFlags.push(flag);
    } else {
      const arr = flagsByItem.get(flag.line_item_id) ?? [];
      arr.push(flag);
      flagsByItem.set(flag.line_item_id, arr);
    }
  }

  const overcharges = bill.flags.filter((f) => f.severity === "overcharge");
  const genericFlags = bill.flags.filter((f) => f.check === "generic_saving");
  const genericSavingTotal = computeGenericSavingTotal(genericFlags);
  const staleFlag = bill.flags.find((f) => f.check === "ceiling_price" && isStaleFlag(f));

  const totalOverchargeNum = Number(bill.total_possible_overcharge ?? 0);
  const hasOvercharge = overcharges.length > 0 || totalOverchargeNum > 0;
  const allUnverified =
    !hasOvercharge &&
    bill.line_items.length > 0 &&
    bill.line_items.every((item) => {
      const fList = flagsByItem.get(item.id) ?? [];
      return fList.some((f) => f.severity === "couldnt_verify");
    });

  const overchargedItemIds = new Set(
    overcharges.map((f) => f.line_item_id).filter((id): id is number => id !== null),
  );

  let summaryHeadline = "";
  let summaryClass = "summary-value-within";
  let summarySentence = "";

  if (hasOvercharge) {
    summaryHeadline = formatMoney(bill.total_possible_overcharge ?? "0.00");
    summaryClass = "summary-value-high";
    const n = overchargedItemIds.size || overcharges.length;
    const totalN = bill.line_items.length;
    summarySentence =
      overchargedItemIds.size > 0 && totalN > 0
        ? `${n} of ${totalN} ${totalN === 1 ? "medicine" : "medicines"} ${n === 1 ? "is" : "are"} priced above reference limits.`
        : `${overcharges.length} billing discrepancy found on this bill.`;
  } else if (allUnverified || (bill.line_items.length === 0 && bill.couldnt_verify_count > 0)) {
    summaryHeadline = "We couldn't check this bill";
    summaryClass = "summary-value-grey";
    summarySentence =
      "The bill image was not clear enough to verify prices reliably. No overcharge is reported.";
  } else {
    summaryHeadline = "No overcharge found";
    summaryClass = "summary-value-within";
    summarySentence =
      bill.couldnt_verify_count > 0
        ? `Verified items are within reference limits; ${bill.couldnt_verify_count} item(s) could not be checked.`
        : "All checked items are within their reference price limits.";
  }

  const subtitleParts = [bill.shop_name, formatDateLabel(bill.bill_date)].filter(Boolean);
  const subtitle = subtitleParts.length > 0 ? subtitleParts.join(" · ") : `Bill #${bill.bill_id}`;
  const checkedDate = formatDateLabel(bill.checked_at ?? bill.created_at);

  const uniqueReferences = Array.from(
    new Set(
      bill.flags
        .map((f) => f.display?.reference)
        .filter((r): r is string => Boolean(r)),
    ),
  );

  return (
    <div className="report-sheet">
      <ReportHeader
        title="BillGuard price report"
        subtitle={subtitle}
        checkedDate={checkedDate}
        itemsCount={bill.line_items.length}
      />

      <section className="report-summary" aria-labelledby="summary-heading">
        <div className="summary-main">
          <div id="summary-heading" className="summary-label">
            Possible overcharge
          </div>
          <div className={`summary-value tabular ${summaryClass}`}>{summaryHeadline}</div>
          <p className="summary-sentence">{summarySentence}</p>
          {genericFlags.length > 0 && genericSavingTotal > 0 && (
            <p className="summary-generic">
              Possible saving with Jan Aushadhi: {formatMoney(genericSavingTotal)}
            </p>
          )}
        </div>

        <div className="summary-actions no-print">
          <button type="button" className="btn btn-indigo" onClick={onDraftComplaint}>
            Write complaint
          </button>
          <button type="button" className="btn btn-outline" onClick={() => window.print()}>
            Download report
          </button>
          <button type="button" className="btn btn-ghost" onClick={onStartOver}>
            Check another bill
          </button>
        </div>
      </section>

      {staleFlag && (
        <div className="notice notice-warn report-banner" role="note">
          NPPA ceiling price list ({staleFlag.display?.reference ?? "dated 30 Sep 2020"}) is older
          than 400 days relative to this bill, so ceiling-price checks are shown as Review rather
          than High.
        </div>
      )}

      <div className="table-wrap">
        <table className="report-table">
          <thead>
            <tr>
              <th scope="col">Medicine</th>
              <th scope="col">You paid</th>
              <th scope="col">Allowed price</th>
              <th scope="col">Result</th>
            </tr>
          </thead>
          <tbody>
            {bill.line_items.map((item) => {
              const rowKey = `item-${item.id}`;
              const isExpanded = Boolean(expandedRows[rowKey]);
              const itemFlags = flagsByItem.get(item.id) ?? [];
              const overchargeFlag = itemFlags.find((f) => f.severity === "overcharge");
              const reviewFlag = itemFlags.find((f) => f.severity === "review");
              const unverifiedFlag = itemFlags.find((f) => f.severity === "couldnt_verify");
              const genericFlag = itemFlags.find((f) => f.check === "generic_saving");

              const paid = Number(item.unit_price);
              const { limit, sourceLine, unitLabel } = resolveLimitAndSource(item, itemFlags);

              let badgeClass = "badge-within";
              let badgeLabel = "Within";
              if (overchargeFlag) {
                badgeClass = "badge-high";
                badgeLabel = overchargeFlag.amount
                  ? `High (+${formatMoney(overchargeFlag.amount)})`
                  : "High";
              } else if (reviewFlag) {
                badgeClass = "badge-review";
                badgeLabel = "Review";
              } else if (unverifiedFlag) {
                badgeClass = "badge-grey";
                badgeLabel = "Not checked";
              }

              const metaParts = [`Qty ${formatQty(item.qty)}`];
              if (item.batch) metaParts.push(`batch ${item.batch}`);
              const evidenceFlags = itemFlags.filter((f) => f.check !== "generic_saving");

              return (
                <Fragment key={rowKey}>
                  <tr
                    className={`report-row ${isExpanded ? "report-row-expanded" : ""}`}
                    tabIndex={0}
                    role="button"
                    aria-expanded={isExpanded}
                    onClick={() => toggleRow(rowKey)}
                    onKeyDown={(e) => handleRowKeyDown(e, rowKey)}
                  >
                    <td className="col-medicine">
                      <div className="med-name">{item.name}</div>
                      <div className="med-meta">{metaParts.join(" · ")}</div>
                    </td>
                    <td className={`col-paid tabular ${overchargeFlag ? "paid-high" : ""}`}>
                      <span className="mobile-label">You paid: </span>
                      {formatMoney(item.unit_price)}
                    </td>
                    <td className="col-allowed">
                      <RangeBar
                        paid={Number.isNaN(paid) ? null : paid}
                        limit={unverifiedFlag ? null : limit}
                        unitLabel={unitLabel}
                        excessAmount={overchargeFlag?.amount}
                        statusLabel={badgeLabel}
                      />
                      <div className="source-line">{sourceLine}</div>
                    </td>
                    <td className="col-result">
                      <span className={`badge ${badgeClass}`}>{badgeLabel}</span>
                    </td>
                  </tr>
                  <tr className={`evidence-row ${isExpanded ? "evidence-row-open" : ""}`}>
                    <td colSpan={4}>
                      <div className="evidence-drawer">
                        {evidenceFlags.length === 0 ? (
                          <p className="evidence-clean">
                            Checked against reference prices — billed within allowed limit.
                          </p>
                        ) : (
                          evidenceFlags.map((flag) => (
                            <FlagEvidenceBlock
                              key={flag.id}
                              flag={flag}
                              rawText={item.raw_text || item.name}
                            />
                          ))
                        )}
                        {genericFlag && (
                          <div className="generic-callout">
                            <strong>Jan Aushadhi option:</strong>{" "}
                            {genericFlag.display?.summary ?? genericFlag.message}
                          </div>
                        )}
                      </div>
                    </td>
                  </tr>
                </Fragment>
              );
            })}

            {billLevelFlags.map((flag) => {
              const rowKey = `flag-${flag.id}`;
              const isExpanded = Boolean(expandedRows[rowKey]);
              const badgeClass =
                flag.severity === "overcharge"
                  ? "badge-high"
                  : flag.severity === "review"
                    ? "badge-review"
                    : "badge-grey";
              const badgeLabel =
                flag.severity === "overcharge"
                  ? flag.amount
                    ? `High (+${formatMoney(flag.amount)})`
                    : "High"
                  : flag.severity === "review"
                    ? "Review"
                    : "Not checked";

              return (
                <Fragment key={rowKey}>
                  <tr
                    className={`report-row ${isExpanded ? "report-row-expanded" : ""}`}
                    tabIndex={0}
                    role="button"
                    aria-expanded={isExpanded}
                    onClick={() => toggleRow(rowKey)}
                    onKeyDown={(e) => handleRowKeyDown(e, rowKey)}
                  >
                    <td className="col-medicine">
                      <div className="med-name">Bill total</div>
                      <div className="med-meta">{getFlagTitle(flag)}</div>
                    </td>
                    <td
                      className={`col-paid tabular ${
                        flag.severity === "overcharge" ? "paid-high" : ""
                      }`}
                    >
                      <span className="mobile-label">You paid: </span>
                      {formatMoney(bill.total_billed)}
                    </td>
                    <td className="col-allowed">
                      <div className="source-line">
                        {flag.display?.summary ?? flag.message}
                      </div>
                    </td>
                    <td className="col-result">
                      <span className={`badge ${badgeClass}`}>{badgeLabel}</span>
                    </td>
                  </tr>
                  <tr className={`evidence-row ${isExpanded ? "evidence-row-open" : ""}`}>
                    <td colSpan={4}>
                      <div className="evidence-drawer">
                        <FlagEvidenceBlock
                          flag={flag}
                          rawText={`Bill total: ${formatMoney(bill.total_billed)}`}
                        />
                      </div>
                    </td>
                  </tr>
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>

      <footer className="report-footer">
        <div className="report-footer-row">
          <div>
            <strong>Reference sources:</strong>{" "}
            {uniqueReferences.length > 0
              ? uniqueReferences.join(" · ")
              : "MRP printed on bill · Indian medicine dataset · NPPA DPCO 2013"}
          </div>
          <div className="tabular">
            <strong>Total billed:</strong> {formatMoney(bill.total_billed)}
          </div>
        </div>
        <div className="report-legal">Generated by BillGuard. Not legal advice.</div>
      </footer>
    </div>
  );
}
