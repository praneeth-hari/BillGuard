import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { BillFlag } from "../types";
import { WhereToSend } from "./WhereToSend";

function flag(check: string, severity: BillFlag["severity"]): BillFlag {
  return {
    id: 1,
    line_item_id: 1,
    check,
    severity,
    amount: null,
    evidence: {},
    confidence: 1,
    message: "",
  };
}

describe("WhereToSend", () => {
  it("always shows the billing desk, consumer helpline and consumer commission steps", () => {
    render(<WhereToSend flags={[]} />);
    expect(screen.getByText(/billing desk/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "1915" })).toHaveAttribute("href", "tel:1915");
    expect(screen.getByText(/District Consumer Commission/i)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "1800-111-255" })).not.toBeInTheDocument();
    expect(screen.queryByText(/Drugs Control/i)).not.toBeInTheDocument();
  });

  it("adds the NPPA helpline when the bill has a price issue", () => {
    render(<WhereToSend flags={[flag("above_mrp", "overcharge")]} />);
    expect(screen.getByRole("link", { name: "1800-111-255" })).toHaveAttribute(
      "href",
      "tel:1800111255",
    );
    expect(screen.getByRole("link", { name: "monitoring-nppa@gov.in" })).toBeInTheDocument();
  });

  it("adds the Drugs Control step only for an expired pack", () => {
    render(<WhereToSend flags={[flag("expiry", "review")]} />);
    expect(screen.getByText(/Drugs Control/i)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "1800-111-255" })).not.toBeInTheDocument();
  });

  it("does not suggest the Drugs Control step for a near-expiry note", () => {
    render(<WhereToSend flags={[flag("expiry", "info")]} />);
    expect(screen.queryByText(/Drugs Control/i)).not.toBeInTheDocument();
  });

  it("tells the user to verify the contact details", () => {
    render(<WhereToSend flags={[]} />);
    expect(screen.getByText(/Confirm them on the official websites/i)).toBeInTheDocument();
  });
});
