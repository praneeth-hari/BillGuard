import { describe, expect, it } from "vitest";
import { DICTIONARIES, formatMoneyInr } from "./index";

describe("i18n dictionaries", () => {
  it("contains every key in en, hi, and te with non-empty strings", () => {
    const enKeys = Object.keys(DICTIONARIES.en).sort();
    const hiKeys = Object.keys(DICTIONARIES.hi).sort();
    const teKeys = Object.keys(DICTIONARIES.te).sort();

    expect(hiKeys).toEqual(enKeys);
    expect(teKeys).toEqual(enKeys);

    for (const lang of ["en", "hi", "te"] as const) {
      const dict = DICTIONARIES[lang];
      for (const key of enKeys) {
        const val = dict[key as keyof typeof dict];
        expect(typeof val, `${lang}.${key} should be string`).toBe("string");
        expect(val.trim().length, `${lang}.${key} should not be empty`).toBeGreaterThan(0);
      }
    }
  });

  it("formats money with en-IN grouping and Latin digits", () => {
    expect(formatMoneyInr(123456)).toBe("₹1,23,456.00");
    expect(formatMoneyInr("15.00")).toBe("₹15.00");
    expect(formatMoneyInr(null)).toBe("—");
  });
});
