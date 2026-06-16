import React from 'react';

/**
 * Animated horizontal score bar (0–100).
 * Color transitions from red → amber → green based on value.
 */
export default function ScoreBar({ score, showValue = true, height = 6 }) {
  const pct = Math.min(100, Math.max(0, score || 0));

  // Interpolated color: red(≤35) → amber(65) → green(≥80)
  const getColor = (v) => {
    if (v >= 80) return 'var(--score-high)';
    if (v >= 50) return 'var(--score-mid)';
    return 'var(--score-low)';
  };

  const color = getColor(pct);

  return (
    <div className="score-bar-wrap">
      <div className="score-bar-track" style={{ height }}>
        <div
          className="score-bar-fill"
          style={{ width: `${pct}%`, background: color, height }}
        />
      </div>
      {showValue && (
        <span className="score-bar-value" style={{ color }}>
          {pct.toFixed(0)}
        </span>
      )}
    </div>
  );
}
