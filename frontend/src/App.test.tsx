import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ComplaintScreen } from "./components/ComplaintScreen";
import { ResultsScreen } from "./components/ResultsScreen";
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
      evidence: { unit_mrp: "30.00", billed_unit_price: "45.00", source_version: "drugs-v1" },
      confidence: 0.96,
      message: "Unit price exceeds printed MRP.",
    },
    {
      id: 11,
      line_item_id: 2,
      check: "ceiling_price",
      severity: "review",
      amount: null,
      evidence: { effective_date: "2020-09-30", stale: true },
      confidence: 0.89,
      message: "NPPA ceiling price list is older than 400 days (stale).",
    },
    {
      id: 12,
      line_item_id: 3,
      check: "above_mrp",
      severity: "couldnt_verify",
      amount: "99.00",
      evidence: { ocr_confidence: 0.62 },
      confidence: 0.62,
      message: "Low OCR confidence; could not verify.",
    },
  ],
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe("ResultsScreen", () => {
  it("groups flags into 3 sections and hides amounts on couldnt_verify", () => {
    render(
      <ResultsScreen bill={SAMPLE_BILL} onDraftComplaint={vi.fn()} onStartOver={vi.fn()} />,
    );

    const overchargeSection = screen.getByRole("region", { name: /Possible overcharges/i });
    const reviewSection = screen.getByRole("region", { name: /Please review/i });
    const unverifiedSection = screen.getByRole("region", { name: /Couldn't verify/i });

    expect(within(overchargeSection).getByText("Dolo 650mg")).toBeInTheDocument();
    expect(within(overchargeSection).getByText(/₹15\.00/)).toBeInTheDocument();

    expect(within(reviewSection).getByText("Azithral 500")).toBeInTheDocument();

    expect(within(unverifiedSection).getByText("BlurMed 250")).toBeInTheDocument();
    expect(
      within(unverifiedSection).getByText(/No amount shown — item could not be verified/i),
    ).toBeInTheDocument();
    expect(within(unverifiedSection).queryByText(/₹99\.00/)).not.toBeInTheDocument();

    // Stale NPPA notice is shown
    expect(screen.getByText(/effective 2020-09-30/i)).toBeInTheDocument();
  });

  it("toggles evidence panel when clicking View evidence", () => {
    render(
      <ResultsScreen bill={SAMPLE_BILL} onDraftComplaint={vi.fn()} onStartOver={vi.fn()} />,
    );

    const buttons = screen.getAllByRole("button", { name: /View evidence/i });
    fireEvent.click(buttons[0]);

    const evidenceRegion = screen.getByRole("region", { name: /Evidence for above_mrp/i });
    expect(within(evidenceRegion).getByText("Dolo 650mg 1 45.00 45.00")).toBeInTheDocument();
    expect(within(evidenceRegion).getByText("drugs-v1")).toBeInTheDocument();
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
