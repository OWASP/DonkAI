import React from 'react';

function PreventionTab({ selectedVuln }) {
  const strategies = selectedVuln.prevention?.strategies || [];

  if (strategies.length === 0) {
    return (
      <div className="tab-content">
        <p className="empty-state">No prevention strategies available.</p>
      </div>
    );
  }

  return (
    <div className="tab-content">
      <div className="tab-section-header">
        <h3>defense strategies</h3>
        <span className="tab-section-count">{strategies.length} sections</span>
      </div>

      <div className="prev-grid">
        {strategies.map((strategy, idx) => {
          const isWarning = strategy.category.toLowerCase().includes('not');
          return (
            <div key={idx} className={`prev-card ${isWarning ? 'prev-card--warning' : ''}`}>
              <div className="prev-card-header">
                <h4 className="prev-card-title">{strategy.category}</h4>
              </div>
              <div className="prev-card-measures">
                {strategy.measures.map((measure, mIdx) => {
                  const colonIdx = measure.indexOf(':');
                  const hasLabel = colonIdx > 0 && colonIdx < 50;
                  return (
                    <div key={mIdx} className="prev-measure">
                      <span className="prev-measure-dot" aria-hidden="true">
                        {isWarning ? '✗' : '-'}
                      </span>
                      <span className="prev-measure-text">
                        {hasLabel ? (
                          <>
                            <strong>{measure.slice(0, colonIdx)}</strong>
                            {measure.slice(colonIdx)}
                          </>
                        ) : (
                          measure
                        )}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default PreventionTab;
