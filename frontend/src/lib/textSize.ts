export type TextSize = "normal" | "large";

const KEY = "billguard.textSize";

export function readTextSize(): TextSize {
  try {
    return window.localStorage.getItem(KEY) === "large" ? "large" : "normal";
  } catch {
    return "normal";
  }
}

export function applyTextSize(size: TextSize): void {
  if (size === "large") {
    document.documentElement.setAttribute("data-text-size", "large");
  } else {
    document.documentElement.removeAttribute("data-text-size");
  }
}

export function saveTextSize(size: TextSize): void {
  try {
    window.localStorage.setItem(KEY, size);
  } catch {
    // Private mode: the choice just will not be remembered.
  }
  applyTextSize(size);
}
