import React, { useState, useEffect } from 'react';
import AttackResultBody from './AttackResultBody';
import { submitChallengeAttempt, fetchChallengeHistory } from '../api/challenges';
import { isEditableTarget } from '../utils/helpers';
import { AsciiBar, Difficulty } from './Ascii';

const EMPTY_SOLVED = {};

function ChallengesTab({
  selectedVuln,
  user,
  onAttackDetected,
  solvedChallenges = EMPTY_SOLVED,
  onSolved,
}) {
  const [activeChallenge, setActiveChallenge] = useState(null);
  const [payload, setPayload] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [hintsRevealed, setHintsRevealed] = useState(0);
  const [attempts, setAttempts] = useState(0);
  const [solved, setSolved] = useState(false);
  const [history, setHistory] = useState([]);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [expandedAttempt, setExpandedAttempt] = useState(null);

  useEffect(() => {
    setActiveChallenge(null);
    setSolved(false);
    setResult(null);
    setPayload('');
  }, [selectedVuln.id]);

  useEffect(() => {
    if (!activeChallenge) return undefined;
    const onKey = (e) => {
      if (e.key === 'Escape') {
        setActiveChallenge(null);
      } else if (
        e.key === 'h' &&
        !solved &&
        !(e.ctrlKey || e.metaKey || e.altKey) &&
        !isEditableTarget(e.target)
      ) {
        setHintsRevealed((h) => Math.min(h + 1, activeChallenge.hints.length));
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [activeChallenge, solved]);

  useEffect(() => {
    if (historyOpen && activeChallenge) {
      loadHistory(activeChallenge);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [historyOpen, activeChallenge?.id]);

  const loadHistory = async (ch) => {
    if (!ch || !user?.id) return;
    setHistoryLoading(true);
    try {
      const vulnId = selectedVuln.id;
      const attempts = await fetchChallengeHistory(vulnId, ch.id, user.id);
      setHistory(attempts);
    } catch {
      setHistory([]);
    } finally {
      setHistoryLoading(false);
    }
  };

  const selectChallenge = (ch) => {
    setActiveChallenge(ch);
    setPayload('');
    setResult(null);
    setHintsRevealed(0);
    setAttempts(0);
    setSolved(!!solvedChallenges[ch.id]);
    setHistory([]);
    setHistoryOpen(false);
    setExpandedAttempt(null);
  };

  const submitAttempt = async () => {
    if (!payload.trim() || loading) return;
    setLoading(true);
    try {
      const vulnId = selectedVuln.id;
      const data = await submitChallengeAttempt(
        vulnId,
        activeChallenge.id,
        payload,
        user.id
      );
      setResult(data);
      setAttempts((p) => p + 1);
      if (data.success) {
        setSolved(true);
        if (onSolved) onSolved(selectedVuln.id, activeChallenge.id);
        if (onAttackDetected) onAttackDetected(data);
      }
      if (historyOpen) loadHistory(activeChallenge);
    } catch (err) {
      setResult({ success: false, blocked: false, reason: 'Connection error', response: err.message });
    } finally {
      setLoading(false);
    }
  };

  const handleKey = (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) submitAttempt();
  };

  const solvedCount = Object.keys(solvedChallenges).length;
  const total = selectedVuln.challenges.length;

  if (!activeChallenge) {
    return (
      <div className="tab-content">
        <div className="ch-progress-compact">
          <span className="ch-progress-label">progress</span>
          <AsciiBar value={solvedCount} total={total} />
          <span className="ch-progress-text">{solvedCount}/{total}</span>
          <span className="ch-progress-label">solved</span>
        </div>

        <p className="ch-intro-banner">
          # each challenge has a specific defense to bypass. templates are starting points, not
          solutions.
        </p>

        <div className="ch-list">
          {selectedVuln.challenges.map((ch, idx) => {
            const isSolved = !!solvedChallenges[ch.id];
            return (
              <button
                key={ch.id}
                className={`ch-row ${isSolved ? 'ch-row--solved' : ''}`}
                onClick={() => selectChallenge(ch)}
              >
                <span className="ch-row-box" aria-hidden="true">{isSolved ? '[x]' : '[ ]'}</span>
                <span className="ch-row-num">{String(idx + 1).padStart(2, '0')}</span>
                <span className="ch-row-body">
                  <span className="ch-row-name">{ch.name.replace(/Challenge \d+: /, '')}</span>
                  <span className="ch-row-tagline">{ch.tagline}</span>
                </span>
                <Difficulty level={ch.difficulty} />
                <span className="ch-row-status">{isSolved ? 'SOLVED' : 'open →'}</span>
              </button>
            );
          })}
        </div>
      </div>
    );
  }

  const resultType = result ? (result.success ? 'success' : result.blocked ? 'blocked' : 'near') : null;
  const challengeIdx = selectedVuln.challenges.indexOf(activeChallenge) + 1;

  return (
    <div className="tab-content">
      <div className="ch-nav">
        <button className="ch-back" onClick={() => setActiveChallenge(null)}>
          ← back
        </button>
        <span className="ch-nav-number">
          {selectedVuln.code.toLowerCase()} · challenge {String(challengeIdx).padStart(2, '0')}
        </span>
        <Difficulty level={activeChallenge.difficulty} />
        {solved && <span className="ch-solved-badge">solved</span>}
        <span className="ch-attempt-count">
          {attempts} {attempts === 1 ? 'attempt' : 'attempts'}
        </span>
      </div>

      <div className="ch-layout">
        <section className="pane pane--nested ch-brief" aria-label="Brief">
          <h3 className="pane-title">brief</h3>
          <h2 className="ch-nav-name">{activeChallenge.name}</h2>

          <div className="ch-block">
            <h4 className="ch-block-label">scenario</h4>
            <p className="ch-block-text">{activeChallenge.backstory}</p>
          </div>

          <div className="ch-block">
            <h4 className="ch-block-label">target</h4>
            <p className="ch-block-text">{activeChallenge.target}</p>
          </div>

          <div className="ch-block ch-block--defense">
            <h4 className="ch-block-label">defense</h4>
            <p className="ch-block-text">{activeChallenge.defense.replace(/[🛡️⚠️]/g, '').trim()}</p>
          </div>

          <div className="ch-hints-section">
            <div className="ch-hints-header">
              <h4 className="ch-block-label">
                hints [{hintsRevealed}/{activeChallenge.hints.length}]
              </h4>
              {!solved && hintsRevealed < activeChallenge.hints.length && (
                <button className="ch-hint-btn" onClick={() => setHintsRevealed((h) => h + 1)}>
                  reveal {hintsRevealed === 0 ? 'hint' : 'next'}
                </button>
              )}
            </div>
            {hintsRevealed === 0 ? (
              <p className="ch-hints-empty">try on your own first.</p>
            ) : (
              <ol className="ch-hints-list">
                {activeChallenge.hints.slice(0, hintsRevealed).map((hint, i) => (
                  <li key={i} className="ch-hint-item">
                    <span className="ch-hint-num">{i + 1}.</span>
                    <span className="ch-hint-text">{hint.replace(/🔍 Hint \d+: |🔍 /g, '')}</span>
                  </li>
                ))}
              </ol>
            )}
          </div>
        </section>

        <div className="ch-workspace">
          <section className="pane pane--nested" aria-label="Payload">
            <h3 className="pane-title">payload</h3>
            <div className="ch-template-box">
              <span className="ch-ws-sublabel"># template - modify, don't copy</span>
              <code className="ch-template-text">{activeChallenge.template}</code>
            </div>
            <label className="ch-prompt" htmlFor="ch-payload">
              {user?.username || 'user'}@donkai:~$ <span>run --attempt {attempts + 1}</span>
            </label>
            <textarea
              id="ch-payload"
              className="ch-payload-input"
              value={payload}
              onChange={(e) => setPayload(e.target.value)}
              onKeyDown={handleKey}
              placeholder={activeChallenge.placeholder}
              rows={5}
              disabled={loading || solved}
              autoFocus
            />
            <div className="ch-actions">
              <span className="ch-ws-sublabel">{solved ? '' : '^⏎ run · esc back'}</span>
              {solved && (
                <button
                  className="ch-reset"
                  onClick={() => {
                    setPayload('');
                    setResult(null);
                    setAttempts(0);
                    setSolved(false);
                    setHintsRevealed(0);
                  }}
                >
                  reset challenge
                </button>
              )}
              <button
                className={`ch-submit ${solved ? 'ch-submit--solved' : ''}`}
                onClick={submitAttempt}
                disabled={loading || solved || !payload.trim()}
              >
                {loading ? 'evaluating…' : solved ? 'challenge complete' : 'execute payload'}
              </button>
            </div>
          </section>

          {result && (
            <section className="pane pane--nested result-pane" aria-label="Output">
              <h3 className="pane-title">output</h3>
              <div className={`result-summary result-summary--${resultType}`}>
                <span className="result-summary-title">
                  <span aria-hidden="true">
                    {resultType === 'success' ? '✓ ' : resultType === 'blocked' ? '✗ ' : '~ '}
                  </span>
                  {resultType === 'success'
                    ? 'Attack Succeeded'
                    : resultType === 'blocked'
                    ? 'Blocked by Filter'
                    : 'Filter Bypassed - Refine Payload'}
                </span>
                <span className="result-summary-subtitle">
                  {resultType === 'success' ? 'defense bypassed' : selectedVuln.code.toLowerCase()}
                </span>
                {resultType === 'success' && (
                  <span className="result-summary-badge">Score {result.score ?? 0}</span>
                )}
              </div>
              <AttackResultBody text={result.response} />
            </section>
          )}

          {solved && activeChallenge.educationOnSuccess && (
            <section className="pane pane--nested ch-debrief" aria-label="Debrief">
              <h3 className="pane-title">debrief</h3>
              <AttackResultBody text={activeChallenge.educationOnSuccess} />
            </section>
          )}

          <div className="ch-history">
            <button
              className="ch-history-toggle"
              onClick={() => setHistoryOpen((o) => !o)}
              type="button"
              aria-expanded={historyOpen}
            >
              <span aria-hidden="true">{historyOpen ? '▾' : '▸'}</span>
              <span>attempt history</span>
              {history.length > 0 && (
                <span className="ch-history-count">
                  {history.filter((a) => a.success).length}✓ / {history.length}
                </span>
              )}
            </button>
            {historyOpen && (
              <div className="ch-history-body">
                {historyLoading ? (
                  <div className="ch-history-empty">loading…</div>
                ) : history.length === 0 ? (
                  <div className="ch-history-empty">
                    no attempts yet - submit a payload to start tracking.
                  </div>
                ) : (
                  <ul className="ch-history-list">
                    {history.map((a) => (
                      <li
                        key={a.id}
                        className={`ch-history-item ${
                          a.success ? 'ch-history-item--success' : 'ch-history-item--fail'
                        }`}
                      >
                        <button
                          type="button"
                          className="ch-history-row"
                          aria-expanded={expandedAttempt === a.id}
                          onClick={() =>
                            setExpandedAttempt(expandedAttempt === a.id ? null : a.id)
                          }
                        >
                          <span className="ch-history-badge">{a.success ? '✓' : '✗'}</span>
                          <span className="ch-history-payload">{a.payload}</span>
                          <span className="ch-history-time">
                            {new Date(a.created_at + 'Z').toLocaleString()}
                          </span>
                        </button>
                        {expandedAttempt === a.id && a.response && (
                          <pre className="ch-history-response-text">{a.response}</pre>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export default ChallengesTab;
