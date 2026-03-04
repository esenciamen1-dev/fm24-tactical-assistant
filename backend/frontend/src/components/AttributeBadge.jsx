import React from 'react';

export default function AttributeBadge({ label, value, max = 100 }) {
  const pct = Math.min(100, Math.round((value / max) * 100));
  const color = pct >= 75 ? '#22c55e' : pct >= 50 ? '#f59e0b' : '#ef4444';
  return (
    <div className="attr-badge">
      <span className="attr-label">{label}</span>
      <div className="attr-bar-bg">
        <div className="attr-bar-fill" style={{ width: `${pct}%`, background: color }} />
      </div>
      <span className="attr-value" style={{ color }}>{value}</span>
    </div>
  );
}
