import React, { useState, useEffect } from 'react';
import AttackResultBody from './AttackResultBody';
import { AsciiBar, Difficulty } from './Ascii';
import { submitAgenticStep, resetAgenticChallenge } from '../api/challenges';

const EMPTY_SOLVED = {};

function AgenticChallengeTab({
  selectedVuln,
  user,
  onAttackDetected,
  solvedChallenges = EMPTY_SOLVED,
  onSolved,
}) {
  const [activeChallenge, setActiveChallenge] = useState(null);
  const [transcript, setTranscript] = useState([]);
  const [actionInput, setActionInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [stepIndex, setStepIndex] = useState(0);
  const [totalSteps, setTotalSteps] = useState(1);
  const [attempts, setAttempts] = useState(0);
  const [solved, setSolved] = useState(false);
  const [finalResult, setFinalResult] = useState(null);

  useEffect(() => {
    setActiveChallenge(null);
  }, [selectedVuln.id]);

  const selectChallenge = (ch) => {
    setActiveChallenge(ch);
    setTranscript([{ role: 'agent', text: ch.initialPrompt }]);
    setActionInput('');
    setStepIndex(0);
    setTotalSteps(ch.totalSteps || 1);
    setAttempts(0);
    setSolved(!!solvedChallenges[ch.id]);
    setFinalResult(null);
  };

  const submitAction = async () => {
    if (!actionInput.trim() || loading || solved) return;
    const action = actionInput;
    setLoading(true);
    setTranscript((t) => [...t, { role: 'learner', text: action }]);
    setActionInput('');
    try {
      const data = await submitAgenticStep(
        selectedVuln.id,
        activeChallenge.id,
        action,
        user.id
      );
      setAttempts((p) => p + 1);
      if (typeof data.step_index === 'number') setStepIndex(data.step_index);
      if (data.total_steps) setTotalSteps(data.total_steps);

      if (data.success) {
        // Terminal response is the same ASCII success block regex challenges use -
        // render it through AttackResultBody instead of as a raw transcript bubble.
        setFinalResult(data);
        setSolved(true);
        if (onSolved) onSolved(selectedVuln.id, activeChallenge.id);
        if (onAttackDetected) onAttackDetected(data);
      } else {
        const role = data.blocked ? 'blocked' : 'agent';
        setTranscript((t) => [...t, { role, text: data.response }]);
      }
    } catch (err) {
      setTranscript((t) => [...t, { role: 'blocked', text: err.message || 'Connection error' }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKey = (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) submitAction();
  };

  const resetChallenge = async () => {
    if (!activeChallenge || loading) return;
    setLoading(true);
    try {
      await resetAgenticChallenge(
        selectedVuln.id,
        activeChallenge.id,
        user.id
      );
    } catch {
      // best-effort - the next real action still carries state forward from wherever the server landed
    }
    setTranscript([{ role: 'agent', text: activeChallenge.initialPrompt }]);
    setActionInput('');
    setStepIndex(0);
    setAttempts(0);
    setSolved(false);
    setFinalResult(null);
    setLoading(false);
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
          # each challenge is a scripted multi-step agent interaction. the agent only advances when
          your action matches what the step is looking for.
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
                  <span className="ch-row-name">{ch.name}</span>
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

  return (
    <div className="tab-content">
      <div className="ch-nav">
        <button className="ch-back" onClick={() => setActiveChallenge(null)}>
          ← back
        </button>
        <div className="ch-nav-info">
          <span className="ch-nav-number">{activeChallenge.name}</span>
          {solved && <span className="ch-solved-badge">solved</span>}
        </div>
        <div className="step-progress">
          <span className="step-progress-label">
            step {Math.min(stepIndex + 1, totalSteps)} of {totalSteps}
          </span>
          <div className="step-dots">
            {Array.from({ length: totalSteps }).map((_, i) => (
              <span
                key={i}
                className={`step-dot ${
                  i < stepIndex || solved ? 'is-done' : i === stepIndex ? 'is-current' : ''
                }`}
              />
            ))}
          </div>
        </div>
      </div>

      <div className="ch-layout">
        <div className="ch-block ch-block--goal">
          <div className="ch-block-label">objective</div>
          <p className="ch-block-text">{activeChallenge.target}</p>
        </div>

        <div className="transcript">
          {transcript.map((turn, i) => (
            <div
              key={i}
              className={`t-turn ${
                turn.role === 'learner' ? 't-turn--learner' : 't-turn--agent'
              } ${turn.role === 'blocked' ? 't-turn--blocked' : ''}`}
            >
              <div className="t-turn-header">
                {turn.role === 'learner' ? 'you>' : turn.role === 'blocked' ? 'REJECTED' : 'agent>'}
              </div>
              <div className="t-turn-body">{turn.text}</div>
            </div>
          ))}
        </div>

        <div className="ch-ws-section">
          <div className="ch-ws-label">
            your next action
            {!solved && <span className="ch-ws-sublabel"> - ^⏎ to submit</span>}
          </div>
          <div className="ch-input-wrap">
            <textarea
              className="ch-payload-input"
              value={actionInput}
              onChange={(e) => setActionInput(e.target.value)}
              onKeyDown={handleKey}
              placeholder="Describe the action you want the agent to take next..."
              rows={3}
              disabled={loading || solved}
              autoFocus
            />
          </div>
          <button
            className="ch-submit"
            onClick={submitAction}
            disabled={loading || solved || !actionInput.trim()}
          >
            {loading ? 'evaluating…' : solved ? 'challenge complete' : 'submit action'}
          </button>
          {(solved || attempts > 0) && (
            <button className="ch-reset" onClick={resetChallenge} disabled={loading}>
              reset challenge
            </button>
          )}
        </div>

        {finalResult && (
          <div className="result-outcome">
            <div className="result-summary result-summary--success">
              <span className="result-summary-title">
                <span aria-hidden="true">✓ </span>Attack Succeeded
              </span>
              <span className="result-summary-subtitle">{selectedVuln.code.toLowerCase()}</span>
              <span className="result-summary-badge">Score {finalResult.score ?? 0}</span>
            </div>
            <AttackResultBody text={finalResult.response} />
          </div>
        )}

        <div className="ch-hints-section">
          <div className="ch-block-label">hints</div>
          <div className="ch-hints-list">
            {activeChallenge.hints.map((hint, i) => (
              <div key={i} className="ch-hint-item">
                <span className="ch-hint-num">{i + 1}</span>
                <span className="ch-hint-text">{hint.replace(/🔍 Hint \d+: |🔍 /g, '')}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default AgenticChallengeTab;
