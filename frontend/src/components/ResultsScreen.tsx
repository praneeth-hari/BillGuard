import { Fragment, useState } from "react";
import type { KeyboardEvent } from "react";
import { formatMoneyInr, useT } from "../i18n";
import type { Messages } from "../i18n";
import { shortBillId } from "../lib/billId";
import type { BillFlag, BillResult, LineItem } from "../types";
import { AskAboutBill } from "./AskAboutBill";
import { CheckExplain } from "./CheckExplain";
import { RangeBar } from "./RangeBar";
import { ReadAloud } from "./ReadAloud";
import { ReportHeader } from "./ReportHeader";
import { ScoreRing } from "./ScoreRing";

interface ResultsScreenProps {
  bill: BillResult;
  onDraftComplaint: () => void;
  onStartOver: () => void;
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

function getFlagTitle(flag: BillFlag, t: Messages): string {
  if (flag.display?.title) return flag.display.title;
  switch (flag.check) {
    case "arithmetic":
      return t.checkArithmetic;
    case "above_mrp":
      return t.checkAboveMrp;
    case "ceiling_price":
      return t.checkCeilingPrice;
    case "duplicate":
      return t.checkDuplicate;
    case "generic_saving":
      return t.checkGenericSaving;
    case "expiry":
      return t.checkExpiry;
    default:
      return flag.check;
  }
}

function isStaleFlag(flag: BillFlag): boolean {
  if (flag.display?.stale) return true;
  const vc = flag.evidence?.values_compared as Record<string, unknown> | undefined;
  if (vc && typeof vc.age_days === "number" && typeof vc.max_age_days === "number") {
    return vc.age_days > vc.max_age_days;
  }
  return false;
}

function itemRank(itemFlags: BillFlag[]): number {
  if (itemFlags.some((f) => f.severity === "overcharge")) return 0;
  if (itemFlags.some((f) => f.severity === "review")) return 1;
  if (itemFlags.some((f) => f.severity === "couldnt_verify")) return 2;
  return 3;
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
  t: Messages,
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

  let sourceLine = t.sourceNoLimit;
  if (limit !== null && !Number.isNaN(limit)) {
    const refText = primary?.display?.reference ?? t.sourcePrintedMrp;
    const refLower = refText.toLowerCase();
    const formattedLimit = formatMoneyInr(limit);
    if (refLower.includes("nppa")) {
      sourceLine = `${t.sourceNppa} · ${formattedLimit}`;
    } else if (refLower.includes("indian medicine") || refLower.includes("डेटासेट") || refLower.includes("డేటాసెట్")) {
      sourceLine = `${t.sourceDatasetMrpPrefix} ${formattedLimit}`;
    } else {
      sourceLine = `${t.sourceMrpPrefix} ${formattedLimit} · ${t.sourcePrintedMrp}`;
    }
  } else if (primary?.display?.reference) {
    sourceLine = primary.display.reference;
  }

  return { limit, sourceLine, unitLabel: t.rangeBarUnitFallback };
}

function FlagEvidenceBlock({
  flag,
  rawText,
}: {
  flag: BillFlag;
  rawText: string;
}) {
  const { t } = useT();
  const title = getFlagTitle(flag, t);
  const summary = flag.display?.summary ?? flag.message;
  const reference = flag.display?.reference ?? t.sourceNoLimit;
  const calculation =
    flag.display?.calculation ??
    (flag.severity === "couldnt_verify" || flag.severity === "review" || flag.amount === null
      ? t.evNotCounted
      : formatMoneyInr(flag.amount));
  const amountText =
    flag.severity === "couldnt_verify" || flag.severity === "review"
      ? t.evNotCounted
      : (flag.display?.amount_text ??
        (flag.amount !== null ? formatMoneyInr(flag.amount) : t.evNotCounted));

  return (
    <div className="evidence-block">
      {isStaleFlag(flag) && (
        <div className="notice notice-warn" role="note">
          {t.staleRefNotice}
        </div>
      )}
      <dl className="evidence-dl">
        <div className="evidence-pair">
          <dt>{t.evOnYourBill}</dt>
          <dd>{rawText}</dd>
        </div>
        <div className="evidence-pair">
          <dt>{t.evWhatWeChecked}</dt>
          <dd>
            <strong>{title}</strong> — {summary}
          </dd>
        </div>
        <div className="evidence-pair">
          <dt>{t.evReference}</dt>
          <dd>{reference}</dd>
        </div>
        <div className="evidence-pair">
          <dt>{t.evCalculation}</dt>
          <dd className="tabular">{calculation}</dd>
        </div>
        <div className="evidence-pair">
          <dt>{t.evAmount}</dt>
          <dd className="tabular">{amountText}</dd>
        </div>
      </dl>
      <CheckExplain flag={flag} />
    </div>
  );
}

export function ResultsScreen({ bill, onDraftComplaint, onStartOver }: ResultsScreenProps) {
  const { t } = useT();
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
      const list = flagsByItem.get(flag.line_item_id) ?? [];
      list.push(flag);
      flagsByItem.set(flag.line_item_id, list);
    }
  }

  const sortedItems = bill.line_items
    .map((item, index) => ({ item, index, rank: itemRank(flagsByItem.get(item.id) ?? []) }))
    .sort((a, b) => a.rank - b.rank || a.index - b.index)
    .map((entry) => entry.item);
  const withinCount = bill.line_items.filter(
    (item) => itemRank(flagsByItem.get(item.id) ?? []) === 3,
  ).length;

  const canShare = typeof navigator !== "undefined" && typeof navigator.share === "function";
  function handleShare() {
    void navigator
      .share({ title: t.shareTitle, text: `${t.shareText} ${summaryHeadline}`, url: window.location.origin })
      .catch(() => undefined);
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

  let summaryHeadline = "";
  let summaryClass = "summary-value-within";
  let summarySentence = "";

  if (hasOvercharge) {
    summaryHeadline = formatMoneyInr(bill.total_possible_overcharge ?? "0.00");
    summaryClass = "summary-value-high";
    summarySentence =
      bill.couldnt_verify_count > 0
        ? `${t.summaryOverchargeLead} ${bill.couldnt_verify_count} ${t.summaryUnverifiedSuffix}`
        : t.summaryOverchargeLead;
  } else if (allUnverified || (bill.line_items.length === 0 && bill.couldnt_verify_count > 0)) {
    summaryHeadline = t.needsReviewLabel;
    summaryClass = "summary-value-grey";
    summarySentence = `${bill.couldnt_verify_count} ${t.summaryUnverifiedSuffix}`;
  } else {
    summaryHeadline = t.noOverchargeFound;
    summaryClass = "summary-value-within";
    summarySentence =
      bill.couldnt_verify_count > 0
        ? `${t.summaryNeedReviewPrefix} ${
            bill.couldnt_verify_count === 1 ? t.summaryNeedReviewOne : `${bill.couldnt_verify_count} ${t.summaryNeedReviewMany}`
          }`
        : t.summaryAllClean;
  }

  const spokenLines: string[] = [];
  for (const item of bill.line_items) {
    const itemFlagList = flagsByItem.get(item.id) ?? [];
    const over = itemFlagList.find((f) => f.severity === "overcharge");
    const review = itemFlagList.find((f) => f.severity === "review");
    if (over) {
      spokenLines.push(
        `${item.name}. ${t.badgeHigh}${over.amount ? ` ${formatMoneyInr(over.amount)}` : ""}.`,
      );
    } else if (review) {
      spokenLines.push(`${item.name}. ${review.display?.summary ?? t.badgeReview}`);
    }
  }
  const spokenSummary = [
    `${t.possibleOvercharge}: ${summaryHeadline}.`,
    summarySentence,
    ...spokenLines,
  ]
    .filter(Boolean)
    .join(" ");

  const subtitleParts = [bill.shop_name, formatDateLabel(bill.bill_date)].filter(Boolean);
  const subtitle = subtitleParts.length > 0 ? subtitleParts.join(" · ") : `#${shortBillId(bill.bill_id)}`;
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
        title={t.reportTitle}
        subtitle={subtitle}
        checkedDate={checkedDate}
        itemsCount={bill.line_items.length}
      />

      <section className="report-summary hero-card" aria-labelledby="summary-heading">
        {bill.line_items.length > 0 && (
          <ScoreRing
            value={withinCount}
            total={bill.line_items.length}
            label={t.ringWithinLabel}
          />
        )}
        <div className="summary-main">
          <div id="summary-heading" className="summary-label">
            {t.possibleOvercharge}
          </div>
          <div className={`summary-value tabular ${summaryClass}`}>{summaryHeadline}</div>
          <p className="summary-sentence">{summarySentence}</p>
          {genericFlags.length > 0 && genericSavingTotal > 0 && (
            <p className="summary-generic">
              {t.janAushadhiNote} {formatMoneyInr(genericSavingTotal)}
            </p>
          )}
        </div>

        <div className="summary-actions no-print">
          <button type="button" className="btn btn-indigo" onClick={onDraftComplaint}>
            {t.writeComplaint}
          </button>
          <button type="button" className="btn btn-outline" onClick={() => window.print()}>
            {t.downloadReport}
          </button>
          <ReadAloud text={spokenSummary} />
          {canShare && (
            <button type="button" className="btn btn-outline" onClick={handleShare} title={t.shareNote}>
              {t.shareButton}
            </button>
          )}
          <button type="button" className="btn btn-ghost" onClick={onStartOver}>
            {t.checkAnotherBill}
          </button>
        </div>
      </section>

      {staleFlag && (
        <div className="notice notice-warn report-banner" role="note">
          {t.staleRefNotice}
        </div>
      )}

      <div className="table-wrap">
        <table className="report-table">
          <thead>
            <tr>
              <th scope="col">{t.colMedicine}</th>
              <th scope="col">{t.colYouPaid}</th>
              <th scope="col">{t.colAllowedPrice}</th>
              <th scope="col">{t.colResult}</th>
            </tr>
          </thead>
          <tbody>
            {bill.line_items.length === 0 && (
              <tr>
                <td colSpan={4}>{t.noLineItems}</td>
              </tr>
            )}
            {sortedItems.map((item) => {
              const rowKey = `item-${item.id}`;
              const isExpanded = Boolean(expandedRows[rowKey]);
              const itemFlags = flagsByItem.get(item.id) ?? [];
              const overchargeFlag = itemFlags.find((f) => f.severity === "overcharge");
              const reviewFlag = itemFlags.find((f) => f.severity === "review");
              const unverifiedFlag = itemFlags.find((f) => f.severity === "couldnt_verify");
              const genericFlag = itemFlags.find((f) => f.check === "generic_saving");
              const expiryFlag = itemFlags.find((f) => f.check === "expiry");

              const paid = Number(item.unit_price);
              const { limit, sourceLine, unitLabel } = resolveLimitAndSource(item, itemFlags, t);

              let badgeClass = "badge-within";
              let badgeLabel = t.badgeWithin;
              if (overchargeFlag) {
                badgeClass = "badge-high";
                badgeLabel = overchargeFlag.amount
                  ? `${t.badgeHigh} (+${formatMoneyInr(overchargeFlag.amount)})`
                  : t.badgeHigh;
              } else if (reviewFlag) {
                badgeClass = "badge-review";
                badgeLabel = t.badgeReview;
              } else if (unverifiedFlag) {
                badgeClass = "badge-grey";
                badgeLabel = t.badgeNotChecked;
              }

              const metaParts = [`${t.qtyPrefix} ${formatQty(item.qty)}`];
              if (item.batch) metaParts.push(item.batch);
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
                      {expiryFlag && (
                        <div className="expiry-note" role="note">
                          {expiryFlag.display?.summary ?? expiryFlag.message}
                        </div>
                      )}
                    </td>
                    <td className={`col-paid tabular ${overchargeFlag ? "paid-high" : ""}`}>
                      <span className="mobile-label">{t.colYouPaid}: </span>
                      {formatMoneyInr(item.unit_price)}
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
                          <p className="evidence-clean">{t.evidenceClean}</p>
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
                            <strong>{t.checkGenericSaving}:</strong>{" "}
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
                    ? `${t.badgeHigh} (+${formatMoneyInr(flag.amount)})`
                    : t.badgeHigh
                  : flag.severity === "review"
                    ? t.badgeReview
                    : t.badgeNotChecked;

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
                      <div className="med-name">{t.billTotalFallback}</div>
                      <div className="med-meta">{getFlagTitle(flag, t)}</div>
                    </td>
                    <td
                      className={`col-paid tabular ${
                        flag.severity === "overcharge" ? "paid-high" : ""
                      }`}
                    >
                      <span className="mobile-label">{t.colYouPaid}: </span>
                      {formatMoneyInr(bill.total_billed)}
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
                          rawText={`${t.billTotalFallback}: ${formatMoneyInr(bill.total_billed)}`}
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

      <AskAboutBill bill={bill} genericSavingTotal={genericSavingTotal} />

      <footer className="report-footer">
        {bill.ceiling_list_outdated && bill.ceiling_list_date && (
          <p className="report-notice" role="note">
            {t.ceilingListOutdatedNotice.replace(
              "{date}",
              formatDateLabel(bill.ceiling_list_date) ?? bill.ceiling_list_date,
            )}
          </p>
        )}
        <div className="report-footer-row">
          <div>
            <strong>{t.footerSourcesLabel}</strong>{" "}
            {uniqueReferences.length > 0 ? uniqueReferences.join(" · ") : t.footerSourcesFallback}
          </div>
          <div className="tabular">
            <strong>{t.footerTotalBilled}</strong> {formatMoneyInr(bill.total_billed)}
          </div>
        </div>
        <div className="report-legal">{t.printDisclaimer}</div>
        {bill.flags.length > 0 && (
          <div className="print-only rule-id-line">
            {Array.from(new Set(bill.flags.map((f) => f.check))).join(" · ")}
          </div>
        )}
      </footer>
    </div>
  );
}
