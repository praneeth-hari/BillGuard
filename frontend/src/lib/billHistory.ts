import type { BillResult, BillStatus } from "../types";
import { isPublicBillId } from "./billId";

export interface BillHistoryEntry {
  bill_id: string;
  shop_name: string | null;
  bill_date: string | null;
  checked_at: string;
  total_possible_overcharge: string | null;
  status: BillStatus;
}

const HISTORY_KEY = "billguard_recent_bills";
export const HISTORY_TTL_MS = 24 * 60 * 60 * 1000;
export const MAX_HISTORY_ITEMS = 5;

function isExpired(checkedAtIso: string, now: number): boolean {
  const ts = Date.parse(checkedAtIso);
  if (Number.isNaN(ts)) return true;
  return now - ts > HISTORY_TTL_MS;
}

export function getBillHistory(now: number = Date.now()): BillHistoryEntry[] {
  try {
    const raw = window.localStorage.getItem(HISTORY_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    const valid: BillHistoryEntry[] = [];
    for (const item of parsed) {
      if (
        item &&
        typeof item === "object" &&
        isPublicBillId(item.bill_id) &&
        typeof item.checked_at === "string" &&
        !isExpired(item.checked_at, now)
      ) {
        valid.push({
          bill_id: item.bill_id,
          shop_name: typeof item.shop_name === "string" ? item.shop_name : null,
          bill_date: typeof item.bill_date === "string" ? item.bill_date : null,
          checked_at: item.checked_at,
          total_possible_overcharge:
            typeof item.total_possible_overcharge === "string"
              ? item.total_possible_overcharge
              : null,
          status: item.status,
        });
      }
    }
    const trimmed = valid.slice(0, MAX_HISTORY_ITEMS);
    if (trimmed.length !== parsed.length) {
      window.localStorage.setItem(HISTORY_KEY, JSON.stringify(trimmed));
    }
    return trimmed;
  } catch {
    return [];
  }
}

export function saveBillToHistory(
  bill: BillResult,
  now: number = Date.now(),
): BillHistoryEntry[] {
  if (bill.status !== "done") {
    return getBillHistory(now);
  }
  const checkedAt = bill.checked_at ?? bill.created_at ?? new Date(now).toISOString();
  const entry: BillHistoryEntry = {
    bill_id: bill.bill_id,
    shop_name: bill.shop_name ?? null,
    bill_date: bill.bill_date ?? null,
    checked_at: checkedAt,
    total_possible_overcharge: bill.total_possible_overcharge ?? null,
    status: bill.status,
  };

  const existing = getBillHistory(now).filter((item) => item.bill_id !== bill.bill_id);
  const next = [entry, ...existing].slice(0, MAX_HISTORY_ITEMS);
  try {
    window.localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
  } catch {
    // ignore storage quota errors
  }
  return next;
}

export function clearBillHistory(): void {
  try {
    window.localStorage.removeItem(HISTORY_KEY);
  } catch {
    // ignore storage errors
  }
}

export function hoursUntilExpiry(checkedAtIso: string, now: number = Date.now()): number {
  const ts = Date.parse(checkedAtIso);
  if (Number.isNaN(ts)) return 0;
  const remainingMs = Math.max(0, ts + HISTORY_TTL_MS - now);
  return Math.max(1, Math.ceil(remainingMs / (60 * 60 * 1000)));
}
