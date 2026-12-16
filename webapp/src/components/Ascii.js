import React from 'react';

// Text-mode widgets shared by the lab views: ██████░░░░ progress and ■■□ difficulty.

export function AsciiBar({ value, total, width = 20 }) {
  const filled = total > 0 ? Math.round((value / total) * width) : 0;
  return (
    <span className="ascii-bar" aria-hidden="true">
      <span className="ascii-bar-fill">{'█'.repeat(filled)}</span>
      {'░'.repeat(width - filled)}
    </span>
  );
}

export function Difficulty({ level = 1 }) {
  const n = Math.max(1, Math.min(3, level));
  return (
    <span className="difficulty" aria-label={`difficulty ${n} of 3`} title={`difficulty ${n} of 3`}>
      <span className="difficulty-on">{'■'.repeat(n)}</span>
      {'□'.repeat(3 - n)}
    </span>
  );
}
