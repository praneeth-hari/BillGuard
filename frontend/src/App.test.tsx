import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { ComplaintScreen } from "./components/ComplaintScreen";
import { ProgressScreen } from "./components/ProgressScreen";
import { ResultsScreen } from "./components/ResultsScreen";
import { UploadScreen } from "./components/UploadScreen";
import type { BillResult } from "./types";

const SAMPLE_BILL: BillResult = {
  bill_id: 7,
  status: "done",
  ocr_confidence: 0.92,
  total_billed: "215.00",
  total_possible_overcharge: "15.00",
  couldnt_verify_count: 1,
  created_at: "2026-12-01T10:00:00Z",
  expires_at: "2026-12-02T10:00:00Z",
  line_items: [
    {
      id: 1,
      line_no: 1,
      raw_text: "Dolo 650mg 1 45.00 45.00",
      name: "Dolo 650mg",
      qty: "1.000",
      unit_price: "45.00",
      amount: "45.00",
      mrp: "30.00",
      batch: "B123",
      item_date: null,
      confidence: 0.96,
      drug_id: 101,
      match_score: 0.99,
    },
    {
      id: 2,
      line_no: 2,
      raw_text: "Azithral 500 1 110.00 110.00",
      name: "Azithral 500",
      qty: "1.000",
      unit_price: "110.00",
      amount: "110.00",
      mrp: null,
      batch: null,
      item_date: null,
      confidence: 0.91,
      drug_id: 102,
      match_score: 0.89,
    },
    {
      id: 3,
      line_no: 3,
      raw_text: "BlurMed 250 1 60.00 60.00",
      name: "BlurMed 250",
      qty: "1.000",
      unit_price: "60.00",
      amount: "60.00",
      mrp: null,
      batch: null,
      item_date: null,
      confidence: 0.62,
      drug_id: null,
      match_score: null,
    },
  ],
  flags: [
    {
      id: 10,
      line_item_id: 1,
      check: "above_mrp",
      severity: "overcharge",
      amount: "15.00",
      evidence: {
        bill_line_text: "Dolo 650mg 1 45.00 45.00",
        values_compared: { unit_price: "45.00", mrp: "30.00", qty: "1" },
      },
      confidence: 0.96,
      message: "Unit price exceeds printed MRP.",
      display: {
        title: "Charged above MRP",
        summary: "Unit price ₹45.00 is higher than MRP ₹30.00.",
        reference: "MRP printed on bill",
        calculation: "(₹45.00 − ₹30.00) × 1 = ₹15.00",
        amount_text: "₹15.00",
        stale: false,
      },
    },
    {
      id: 11,
      line_item_id: 2,
      check: "ceiling_price",
      severity: "review",
      amount: null,
      evidence: {
        values_compared: { effective_date: "2020-09-30", age_days: 2227, max_age_days: 400 },
      },
      confidence: 0.89,
      message: "Reference price list may be outdated.",
      display: {
        title: "Above government ceiling price",
        summary: "NPPA ceiling price list is 2227 days old (older than 400 days); please verify.",
        reference: "NPPA ceiling price list, order DPCO 2013, effective 30 Sep 2020",
        calculation: "Not counted (reference price list is outdated)",
        amount_text: "Not counted",
        stale: true,
      },
    },
    {
      id: 12,
      line_item_id: 3,
      check: "above_mrp",
      severity: "couldnt_verify",
      amount: "99.00",
      evidence: { values_compared: { ocr_confidence: 0.62 } },
      confidence: 0.62,
      message: "Low OCR confidence; could not verify.",
      display: {
        title: "Charged above MRP",
        summary: "Bill text was not clear enough to verify reliably.",
        reference: "MRP reference",
        calculation: "Not calculated (could not verify)",
        amount_text: "Not counted",
        stale: false,
      },
    },
    {
      id: 13,
      line_item_id: 1,
      check: "generic_saving",
      severity: "info",
      amount: null,
      evidence: {
        values_compared: {
          billed_unit_price: "45.00",
          generic_unit_price: "10.00",
          qty: "1",
          possible_saving: "35.00",
        },
      },
      confidence: 0.96,
      message: "Cheaper generic available.",
      display: {
        title: "Cheaper generic available",
        summary: "Paracetamol 650mg costs ₹10.00 per unit instead of ₹45.00.",
        reference: "Jan Aushadhi (PMBJP) generic list (pmbjp-2026)",
        calculation: "(₹45.00 − ₹10.00) × 1 = ₹35.00",
        amount_text: "₹35.00",
        stale: false,
      },
    },
  ],
};

afterEach(() => {
  vi.restoreAllMocks();
  vi.useRealTimers();
});

describe("ResultsScreen", () => {
  it("groups flags, shows generic saving summary, and hides amounts on couldnt_verify", () => {
    render(
      <ResultsScreen bill={SAMPLE_BILL} onDraftComplaint={vi.fn()} onStartOver={vi.fn()} />,
    );

    const overchargeSection = screen.getByRole("region", { name: /Possible overcharges/i });
    const reviewSection = screen.getByRole("region", { name: /Please review/i });
    const unverifiedSection = screen.getByRole("region", { name: /Couldn't verify/i });

    expect(within(overchargeSection).getByText("Dolo 650mg")).toBeInTheDocument();
    expect(within(overchargeSection).getByText("Charged above MRP")).toBeInTheDocument();
    expect(within(overchargeSection).queryByText("above_mrp")).not.toBeInTheDocument();

    expect(within(reviewSection).getByText("Azithral 500")).toBeInTheDocument();
    expect(screen.getByText(/Possible saving with generics/i)).toBeInTheDocument();
    expect(screen.getByText("₹35.00")).toBeInTheDocument();

    expect(within(unverifiedSection).getByText("BlurMed 250")).toBeInTheDocument();
    expect(
      within(unverifiedSection).getByText(/No amount shown — item could not be verified/i),
    ).toBeInTheDocument();
    expect(within(unverifiedSection).queryByText(/₹99\.00/)).not.toBeInTheDocument();

    expect(screen.getByText(/effective 30 Sep 2020/i)).toBeInTheDocument();
  });

  it("toggles evidence panel with ordered human labels and rule id", () => {
    render(
      <ResultsScreen bill={SAMPLE_BILL} onDraftComplaint={vi.fn()} onStartOver={vi.fn()} />,
    );

    const buttons = screen.getAllByRole("button", { name: /View evidence/i });
    fireEvent.click(buttons[0]);

    const evidenceRegion = screen.getByRole("region", {
      name: /Evidence for Charged above MRP/i,
    });
    expect(within(evidenceRegion).getByText("On your bill")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("What we checked")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("Reference")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("Calculation")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("Amount")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("MRP printed on bill")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("(₹45.00 − ₹30.00) × 1 = ₹15.00")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("Rule id: above_mrp")).toBeInTheDocument();
  });
});

describe("ProgressScreen", () => {
  it("shows elapsed seconds and a friendly message after 30s", () => {
    vi.useFakeTimers();
    render(<ProgressScreen billId={7} status="ocr" error={null} onRetry={vi.fn()} />);

    expect(screen.getByText(/0s/)).toBeInTheDocument();
    act(() => {
      vi.advanceTimersByTime(31000);
    });
    expect(screen.getByText(/31s/)).toBeInTheDocument();
    expect(screen.getByText(/Still working/i)).toBeInTheDocument();
  });
});

describe("App footer", () => {
  it("shows the non-legal-advice disclaimer footer", () => {
    render(<App />);
    expect(
      screen.getByText(/BillGuard checks bills against official reference prices\. It is not legal advice\./i),
    ).toBeInTheDocument();
  });
});

describe("ComplaintScreen", () => {
  it("loads draft and copies it to clipboard when Copy draft is clicked", async () => {
    const draftBody = "Dear Sir/Madam, Please review Bill [Bill number].";
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          id: 1,
          bill_id: 7,
          language: "en",
          body: draftBody,
          created_at: "2026-12-01T10:05:00Z",
        }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    render(<ComplaintScreen billId={7} onBack={vi.fn()} />);

    const textarea = await screen.findByLabelText(/Editable complaint letter/i);
    await waitFor(() => expect(textarea).toHaveValue(draftBody));

    const copyBtn = screen.getByRole("button", { name: /Copy draft/i });
    fireEvent.click(copyBtn);

    await waitFor(() => expect(writeText).toHaveBeenCalledWith(draftBody));
    expect(screen.getByRole("button", { name: /Copied!/i })).toBeInTheDocument();
  });
});

describe("UploadScreen & wake-up banner", () => {
  it("uploads bundled sample bill when Try a sample bill is clicked", async () => {
    const onUpload = vi.fn().mockResolvedValue(undefined);
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(new Blob(["pngdata"], { type: "image/png" }), { status: 200 }),
    );

    render(<UploadScreen onUpload={onUpload} isSubmitting={false} error={null} />);
    fireEvent.click(screen.getByRole("button", { name: /Try a sample bill/i }));

    await waitFor(() => expect(onUpload).toHaveBeenCalledTimes(1));
    const uploadedFile = onUpload.mock.calls[0][0] as File;
    expect(uploadedFile.name).toBe("sample-bill.png");
  });

  it("shows wake-up banner when first API request takes more than 10s", async () => {
    vi.useFakeTimers();
    vi.spyOn(globalThis, "fetch").mockImplementation(
      (input) => {
        if (String(input).includes("sample-bill.png")) {
          return Promise.resolve(
            new Response(new Blob(["pngdata"], { type: "image/png" }), { status: 200 }),
          );
        }
        return new Promise(() => {});
      },
    );

    render(<App />);
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: /Try a sample bill/i }));
    });

    act(() => {
      vi.advanceTimersByTime(10500);
    });
    expect(
      screen.getByText(/Free demo server is waking up, this can take up to a minute\./i),
    ).toBeInTheDocument();
  });
});
