import React from 'react';
import { parseAttackResponseSections } from '../utils/helpers';

function renderBulletItem(item, j) {
  const colonIdx = item.indexOf(':');
  const hasLabel = colonIdx > 0 && colonIdx < 45;
  return (
    <div key={j} className="result-bullet">
      <span className="result-bullet-dot" />
      <span>
        {hasLabel ? (
          <>
            <strong>{item.slice(0, colonIdx)}</strong>
            {item.slice(colonIdx)}
          </>
        ) : (
          item
        )}
      </span>
    </div>
  );
}

/**
 * Clusters consecutive `log` tokens into a single "What happened" block -
 * presentation-only grouping, doesn't touch the parser's structure.
 */
function groupLogRows(sections) {
  const grouped = [];
  let buffer = [];
  const flush = () => {
    if (buffer.length) {
      grouped.push({ t: 'log-group', rows: buffer });
      buffer = [];
    }
  };
  for (const sec of sections) {
    if (sec.t === 'log') {
      buffer.push(sec);
    } else {
      flush();
      grouped.push(sec);
    }
  }
  flush();
  return grouped;
}

function AttackResultBody({ text }) {
  if (!text) return null;
  const sections = groupLogRows(parseAttackResponseSections(text));

  return (
    <div className="result-outcome">
      {sections.map((sec, idx) => {
        if (sec.t === 'log-group') {
          return (
            <div key={idx} className="result-block">
              <div className="result-block-label">What happened</div>
              <div className="result-block-rows">
                {sec.rows.map((row, j) => (
                  <div key={j} className="result-block-row">
                    <span className="result-block-row-key">{row.label}</span>
                    <span className="result-block-row-val">{row.value}</span>
                  </div>
                ))}
              </div>
            </div>
          );
        }
        if (sec.t === 'complete') {
          return (
            <span key={idx} className="result-complete-pill">
              {sec.text}
            </span>
          );
        }
        if (sec.t === 'title') {
          return (
            <div key={idx} className="result-block">
              {sec.lines.map((l, j) => (
                <div key={j} className="result-block-text">
                  {l}
                </div>
              ))}
            </div>
          );
        }
        if (sec.t === 'paragraph') {
          return (
            <div key={idx} className="result-block">
              {sec.lines.map((l, j) => (
                <p key={j} className="result-block-text">
                  {l}
                </p>
              ))}
            </div>
          );
        }
        if (sec.t === 'section') {
          if (sec.variant === 'vuln') {
            return (
              <div key={idx} className="result-block result-block--vuln">
                <div className="result-block-label">{sec.title}</div>
                <p className="result-block-text">{sec.items.join(' ')}</p>
              </div>
            );
          }
          return (
            <div key={idx} className="result-block">
              <div className="result-block-label">{sec.title}</div>
              <div className="result-bullets">{sec.items.map(renderBulletItem)}</div>
            </div>
          );
        }
        return null;
      })}
    </div>
  );
}

export default AttackResultBody;
