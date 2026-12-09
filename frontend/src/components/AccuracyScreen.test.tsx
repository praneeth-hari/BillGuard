import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import accuracy from "../data/accuracy.json";
import { AccuracyScreen } from "./AccuracyScreen";

describe("AccuracyScreen", () => {
  it("shows the measured results, including the weak spots", () => {
    render(<AccuracyScreen onBack={vi.fn()} />);

    expect(screen.getByRole("heading", { name: /how accurate is billguard/i })).toBeInTheDocument();
    expect(screen.getByText(String(accuracy.bills_evaluated))).toBeInTheDocument();
    expect(screen.getByRole("rowheader", { name: /poor scan/i })).toBeInTheDocument();
    expect(screen.getByText(/Recall is below 50%/i)).toBeInTheDocument();
    expect(screen.getByText(/ceiling-price list we hold is from April 2026/i)).toBeInTheDocument();
  });

  it("calls onBack", () => {
    const onBack = vi.fn();
    render(<AccuracyScreen onBack={onBack} />);
    fireEvent.click(screen.getByRole("button", { name: /back/i }));
    expect(onBack).toHaveBeenCalledTimes(1);
  });
});
