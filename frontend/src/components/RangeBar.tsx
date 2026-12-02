import { formatMoneyInr, useT } from "../i18n";

export interface RangePositions {
  allowedPct: number;
  tickPct: number;
  dotPct: number;
  isHigh: boolean;
}

function clamp(val: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, val));
}

export function computeRangePositions(
  paid: number | null,
  limit: number | null,
): RangePositions | null {
  if (
    paid === null ||
    limit === null ||
    Number.isNaN(paid) ||
    Number.isNaN(limit) ||
    paid < 0 ||
    limit <= 0
  ) {
    return null;
  }

  const scaleMax = Math.max(paid, limit, 0.01) * 1.25;
  const rawLimitPct = (limit / scaleMax) * 100;
  const rawPaidPct = (paid / scaleMax) * 100;

  return {
    allowedPct: clamp(rawLimitPct, 0, 100),
    tickPct: clamp(rawLimitPct, 2, 98),
    dotPct: clamp(rawPaidPct, 3, 97),
    isHigh: paid > limit,
  };
}

interface RangeBarProps {
  paid: number | null;
  limit: number | null;
  unitLabel?: string;
  excessAmount?: string | null;
  statusLabel?: string;
}

export function formatRupees(value: number | null): string {
  if (value === null || Number.isNaN(value)) return "—";
  return formatMoneyInr(value);
}

export function RangeBar({
  paid,
  limit,
  unitLabel,
  excessAmount,
  statusLabel,
}: RangeBarProps) {
  const { t } = useT();
  const unit = unitLabel ?? t.rangeBarUnitFallback;
  const positions = computeRangePositions(paid, limit);

  let ariaLabel = "";
  if (positions === null) {
    ariaLabel = `${t.rangeBarPaidLabel} ${formatRupees(paid)} / ${unit}. ${t.rangeBarNoLimit}. ${
      statusLabel ?? t.badgeNotChecked
    }.`;
  } else if (positions.isHigh) {
    const diff =
      excessAmount && !Number.isNaN(Number(excessAmount))
        ? formatMoneyInr(excessAmount)
        : formatMoneyInr(paid! - limit!);
    ariaLabel = `${t.rangeBarPaidLabel} ${formatRupees(paid)} / ${unit}. ${t.rangeBarAllowedLabel} ${formatRupees(
      limit,
    )}. ${t.rangeBarOverByLabel} ${diff} / ${unit}.`;
  } else {
    ariaLabel = `${t.rangeBarPaidLabel} ${formatRupees(paid)} / ${unit}. ${t.rangeBarAllowedLabel} ${formatRupees(
      limit,
    )}. ${t.badgeWithin}.`;
  }

  if (positions === null) {
    return (
      <div className="range-bar" role="img" aria-label={ariaLabel}>
        <div className="range-track range-track-dashed" />
      </div>
    );
  }

  return (
    <div className="range-bar" role="img" aria-label={ariaLabel}>
      <div className="range-track">
        <div className="range-allowed" style={{ width: `${positions.allowedPct}%` }} />
        <div className="range-tick" style={{ left: `${positions.tickPct}%` }} />
        <div
          className={`range-dot ${positions.isHigh ? "range-dot-high" : "range-dot-within"}`}
          style={{ left: `${positions.dotPct}%` }}
        />
      </div>
    </div>
  );
}
