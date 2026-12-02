import { useState } from "react";
import { useT } from "../i18n";
import { readTextSize, saveTextSize } from "../lib/textSize";
import type { TextSize } from "../lib/textSize";

export function TextSizeToggle() {
  const { t } = useT();
  const [size, setSize] = useState<TextSize>(readTextSize);

  function choose(next: TextSize) {
    setSize(next);
    saveTextSize(next);
  }

  return (
    <div className="header-lang-switch no-print" role="group" aria-label={t.textSizeLabel}>
      <button
        type="button"
        className={`header-lang-btn ${size === "normal" ? "header-lang-btn-active" : ""}`}
        aria-pressed={size === "normal"}
        aria-label={t.textSizeNormal}
        onClick={() => choose("normal")}
      >
        A
      </button>
      <button
        type="button"
        className={`header-lang-btn header-size-large ${size === "large" ? "header-lang-btn-active" : ""}`}
        aria-pressed={size === "large"}
        aria-label={t.textSizeLarge}
        onClick={() => choose("large")}
      >
        A
      </button>
    </div>
  );
}
