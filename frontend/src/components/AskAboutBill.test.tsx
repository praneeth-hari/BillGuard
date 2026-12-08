import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { BillFlag, BillResult } from "../types";
import { AskAboutBill } from "./AskAboutBill";
import { CheckExplain } from "./CheckExplain";

function flag(partial: Partial<BillFlag> & Pick<BillFlag, "id" | "check" | "severity">): BillFlag {
  return {
    line_item_id: 1,
    amount: null,
    evidence: {},
    confidence: 1,
    message: "",
    ...partial,
  };
}

function bill(flags: BillFlag[], overcharge: string | null = null): BillResult {
  return {
    bill_id: "testBillId000000000001",
    status: "done",
    ocr_confidence: 0.9,
    total_billed: "250.00",
    total_possible_overcharge: overcharge,
    couldnt_verify_count: 0,
    line_items: [
      {
        id: 1,
        line_no: 1,
        raw_text: "Avomine",
        name: "Avomine 25mg",
        qty: "1",
        unit_price: "130.00",
        amount: "130.00",
        mrp: "100.00",
        batch: null,
        item_date: null,
        confidence: 1,
        drug_id: null,
        match_score: null,
      },
    ],
    flags,
    created_at: "2026-12-02T00:00:00Z",
    expires_at: "2026-12-03T00:00:00Z",
  };
}

describe("AskAboutBill", () => {
  it("answers from the report and says it is not a chatbot", () => {
    render(
      <AskAboutBill
        bill={bill(
          [
            flag({
              id: 1,
              check: "above_mrp",
              severity: "overcharge",
              amount: "30.00",
              message: "Charged above MRP.",
            }),
          ],
          "30.00",
        )}
        genericSavingTotal={0}
      />,
    );
    expect(screen.getByText(/not a chatbot/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Why was something flagged/i }));
    expect(screen.getByText(/Avomine 25mg/)).toBeInTheDocument();
    expect(screen.getByText(/Charged above MRP/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /How much could I get back/i }));
    expect(screen.getByText("₹30.00")).toBeInTheDocument();
    expect(screen.getByText(/not counted/i)).toBeInTheDocument();
  });

  it("says so plainly when nothing was found", () => {
    render(<AskAboutBill bill={bill([])} genericSavingTotal={0} />);
    fireEvent.click(screen.getByRole("button", { name: /Why was something flagged/i }));
    expect(screen.getByText(/Nothing was flagged/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /How much could I get back/i }));
    expect(screen.getByText(/No overcharge amount was found/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Which items could not be checked/i }));
    expect(screen.getByText(/Every line could be checked/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /How can I save money/i }));
    expect(screen.getByText(/No cheaper generic/i)).toBeInTheDocument();
  });

  it("lists unchecked items and the generic saving, and explains privacy", () => {
    render(
      <AskAboutBill
        bill={bill([flag({ id: 2, check: "drug_matching", severity: "couldnt_verify" })])}
        genericSavingTotal={128.84}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: /Which items could not be checked/i }));
    expect(screen.getByText("Avomine 25mg")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /How can I save money/i }));
    expect(screen.getByText("₹128.84")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Is my bill stored/i }));
    expect(screen.getByText(/24 hours/i)).toBeInTheDocument();
  });

  it("closes the answer when the same question is pressed again", () => {
    render(<AskAboutBill bill={bill([])} genericSavingTotal={0} />);
    const button = screen.getByRole("button", { name: /What should I do next/i });
    fireEvent.click(button);
    expect(screen.getByText(/Show the report to the billing desk/i)).toBeInTheDocument();
    fireEvent.click(button);
    expect(screen.queryByText(/Show the report to the billing desk/i)).not.toBeInTheDocument();
  });
});

describe("CheckExplain", () => {
  it("explains an above-MRP flag in plain words", () => {
    render(<CheckExplain flag={flag({ id: 1, check: "above_mrp", severity: "overcharge" })} />);
    expect(screen.getByText(/most a shop may charge/i)).toBeInTheDocument();
    expect(screen.getByText(/correct the rate and refund/i)).toBeInTheDocument();
  });

  it("explains a review-level ceiling flag as old data, not an accusation", () => {
    render(<CheckExplain flag={flag({ id: 1, check: "ceiling_price", severity: "review" })} />);
    expect(screen.getByText(/we cannot say this is an overcharge/i)).toBeInTheDocument();
  });

  it("explains an unchecked line whatever the check was", () => {
    render(<CheckExplain flag={flag({ id: 1, check: "drug_matching", severity: "couldnt_verify" })} />);
    expect(screen.getByText(/not counted as an overcharge/i)).toBeInTheDocument();
  });

  it("shows nothing for an unknown check", () => {
    const { container } = render(
      <CheckExplain flag={flag({ id: 1, check: "mystery", severity: "overcharge" })} />,
    );
    expect(container).toBeEmptyDOMElement();
  });
});
