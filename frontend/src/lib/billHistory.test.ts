import { afterEach, describe, expect, it } from "vitest";
import type { BillResult } from "../types";
import {
  clearBillHistory,
  getBillHistory,
  HISTORY_TTL_MS,
  saveBillToHistory,
} from "./billHistory";

function pid(n: number): string {
  return `testBillId${String(n).padStart(12, "0")}`;
}

function makeBill(id: number, checkedAtIso: string, overcharge: string | null = "15.00"): BillResult {
  return {
    bill_id: pid(id),
    status: "done",
    shop_name: `Shop ${id}`,
    bill_date: "2026-12-01",
    checked_at: checkedAtIso,
    ocr_confidence: 0.95,
    total_billed: "100.00",
    total_possible_overcharge: overcharge,
    couldnt_verify_count: 0,
    created_at: checkedAtIso,
    expires_at: checkedAtIso,
    line_items: [
      {
        id: 1,
        line_no: 1,
        raw_text: "Secret medicine line",
        name: "Dolo 650",
        qty: "1",
        unit_price: "100.00",
        amount: "100.00",
        mrp: "85.00",
        batch: "B1",
        item_date: null,
        confidence: 0.95,
        drug_id: 1,
        match_score: 0.99,
      },
    ],
    flags: [],
  };
}

afterEach(() => {
  clearBillHistory();
});

describe("billHistory", () => {
  it("stores at most 5 bills and never stores line items or sensitive fields", () => {
    const now = Date.parse("2026-12-02T12:00:00Z");
    for (let i = 1; i <= 7; i++) {
      saveBillToHistory(makeBill(i, "2026-12-02T11:00:00Z"), now);
    }

    const items = getBillHistory(now);
    expect(items).toHaveLength(5);
    expect(items.map((x) => x.bill_id)).toEqual([7, 6, 5, 4, 3].map(pid));

    const raw = JSON.parse(window.localStorage.getItem("billguard_recent_bills")!) as Record<
      string,
      unknown
    >[];
    for (const entry of raw) {
      expect(Object.keys(entry).sort()).toEqual([
        "bill_date",
        "bill_id",
        "checked_at",
        "shop_name",
        "status",
        "total_possible_overcharge",
      ]);
      expect(entry).not.toHaveProperty("line_items");
      expect(entry).not.toHaveProperty("flags");
    }
  });

  it("prunes entries older than 24 hours and clears on demand", () => {
    const now = Date.parse("2026-12-02T12:00:00Z");
    const oldIso = new Date(now - HISTORY_TTL_MS - 60_000).toISOString();
    const freshIso = new Date(now - 3_600_000).toISOString();

    saveBillToHistory(makeBill(1, oldIso), now);
    saveBillToHistory(makeBill(2, freshIso), now);

    const items = getBillHistory(now);
    expect(items.map((x) => x.bill_id)).toEqual([pid(2)]);

    clearBillHistory();
    expect(getBillHistory(now)).toEqual([]);
  });

  it("drops entries saved with old numeric ids", () => {
    const now = Date.parse("2026-12-02T12:00:00Z");
    window.localStorage.setItem(
      "billguard_recent_bills",
      JSON.stringify([{ bill_id: 7, checked_at: "2026-12-02T11:00:00Z", status: "done" }]),
    );
    expect(getBillHistory(now)).toEqual([]);
  });
});
