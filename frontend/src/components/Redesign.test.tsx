import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { I18nProvider } from "../i18n";
import { ScoreRing } from "./ScoreRing";
import { TextSizeToggle } from "./TextSizeToggle";

afterEach(() => {
  document.documentElement.removeAttribute("data-text-size");
  window.localStorage.clear();
});

describe("ScoreRing", () => {
  it("reads out the whole score for screen readers", () => {
    render(<ScoreRing value={3} total={5} label="items within limit" animate={false} />);
    expect(screen.getByRole("img", { name: "3 / 5 items within limit" })).toBeInTheDocument();
  });
});

describe("TextSizeToggle", () => {
  it("switches to larger text and remembers it", () => {
    render(
      <I18nProvider>
        <TextSizeToggle />
      </I18nProvider>,
    );
    fireEvent.click(screen.getByRole("button", { name: /Larger text size/i }));
    expect(document.documentElement.getAttribute("data-text-size")).toBe("large");
    expect(window.localStorage.getItem("billguard.textSize")).toBe("large");

    fireEvent.click(screen.getByRole("button", { name: /Normal text size/i }));
    expect(document.documentElement.hasAttribute("data-text-size")).toBe(false);
  });
});
