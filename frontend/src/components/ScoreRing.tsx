import { useEffect, useState } from "react";

interface ScoreRingProps {
  value: number;
  total: number;
  label: string;
  /** Pass false to skip the count-up (tests, print, reduced motion are handled too). */
  animate?: boolean;
}

function prefersReducedMotion(): boolean {
  return (
    typeof window !== "undefined" &&
    typeof window.matchMedia === "function" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

/** Ring showing "value / total" with the label under it. The count-up is cosmetic only. */
export function ScoreRing({ value, total, label, animate = true }: ScoreRingProps) {
  const skip = !animate || prefersReducedMotion() || total === 0;
  const [shown, setShown] = useState(skip ? value : 0);

  useEffect(() => {
    if (skip) {
      setShown(value);
      return;
    }
    const start = performance.now();
    const duration = 900;
    let frame = 0;
    const tick = (now: number) => {
      const progress = Math.min(1, (now - start) / duration);
      setShown(Math.round(value * (1 - Math.pow(1 - progress, 3))));
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [value, skip]);

  const radius = 52;
  const circumference = 2 * Math.PI * radius;
  const fraction = total > 0 ? Math.min(1, shown / total) : 0;

  return (
    <div
      className="score-ring-wrap"
      role="img"
      aria-label={`${value} / ${total} ${label}`}
    >
      <svg viewBox="0 0 120 120" width="132" height="132" aria-hidden="true">
        <circle cx="60" cy="60" r={radius} className="score-ring-track" />
        <circle
          cx="60"
          cy="60"
          r={radius}
          className="score-ring-fill"
          strokeDasharray={`${circumference * fraction} ${circumference}`}
          transform="rotate(-90 60 60)"
        />
      </svg>
      <div className="score-ring-text" aria-hidden="true">
        <span className="score-ring-num tabular">
          {shown} / {total}
        </span>
        <span className="score-ring-label">{label}</span>
      </div>
    </div>
  );
}
