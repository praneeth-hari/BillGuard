import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ReadAloud } from "./ReadAloud";

class FakeUtterance {
  text: string;
  lang = "";
  voice: unknown = null;
  onend: (() => void) | null = null;
  onerror: (() => void) | null = null;
  constructor(text: string) {
    this.text = text;
  }
}

describe("ReadAloud", () => {
  const speak = vi.fn();
  const cancel = vi.fn();

  beforeEach(() => {
    speak.mockClear();
    cancel.mockClear();
    vi.stubGlobal("SpeechSynthesisUtterance", FakeUtterance);
    Object.defineProperty(window, "speechSynthesis", {
      configurable: true,
      value: { speak, cancel, getVoices: () => [{ lang: "en-IN", name: "Test" }] },
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    // @ts-expect-error remove the test double
    delete window.speechSynthesis;
  });

  it("speaks the summary with an Indian English voice and can be stopped", () => {
    render(<ReadAloud text="Possible overcharge: ₹30.00." />);

    fireEvent.click(screen.getByRole("button", { name: "Listen" }));
    expect(speak).toHaveBeenCalledTimes(1);
    const utterance = speak.mock.calls[0][0] as FakeUtterance;
    expect(utterance.text).toBe("Possible overcharge: ₹30.00.");
    expect(utterance.lang).toBe("en-IN");

    fireEvent.click(screen.getByRole("button", { name: "Stop" }));
    expect(cancel).toHaveBeenCalled();
  });

  it("renders nothing when the browser has no speech support", () => {
    // @ts-expect-error remove the test double
    delete window.speechSynthesis;
    const { container } = render(<ReadAloud text="x" />);
    expect(container).toBeEmptyDOMElement();
  });
});
