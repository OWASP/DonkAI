import React, { useState } from 'react';
import OverviewTab from './OverviewTab';
import PreventionTab from './PreventionTab';
import ChallengesTab from './ChallengesTab';
import { AsciiBar } from './Ascii';
import AgenticChallengeTab from './AgenticChallengeTab';
import { TRACK_LABELS } from '../utils/tracks';

function LabOverview({ trackSummaries, onOpenTrack }) {
  return (
    <div className="lab-welcome">
      <h1 className="lab-welcome-title">lab</h1>
      <p className="lab-intro">
        A deliberately vulnerable chatbot lab. Every category hides scripted defenses for you to
        get past - no real model, fully deterministic. Pick a track to start.
      </p>
      <ul className="track-overview">
        {trackSummaries.map((t) => (
          <li key={t.id} className={`track-card track-${t.id}`}>
            <button type="button" className="track-open-btn" onClick={() => onOpenTrack(t.id)}>
              <span className="track-card-label">{t.label}</span>
              <span className="track-card-title">{t.title}</span>
              <span className="track-card-bar">
                <AsciiBar value={t.solved} total={t.total} />
              </span>
              <span className="track-card-count">
                {t.solved}/{t.total} solved
              </span>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

function LabView({
  selectedVuln,
  track,
  trackSummaries = [],
  onOpenTrack = () => {},
  user,
  onAttackDetected,
  solved,
  onSolved,
}) {
  const [selectedTab, setSelectedTab] = useState('overview');

  if (!selectedVuln && !track) {
    return <LabOverview trackSummaries={trackSummaries} onOpenTrack={onOpenTrack} />;
  }

  if (!selectedVuln) {
    return (
      <div className="lab-welcome">
        <h1 className="lab-welcome-title">{TRACK_LABELS[track] || 'OWASP Top 10 for LLMs'}</h1>
        <p className="lab-intro">
          A deliberately vulnerable chatbot lab. Every category hides scripted defenses for you to
          get past - no real model, fully deterministic.
        </p>

        <dl className="man-page">
          <dt>usage</dt>
          <dd>Pick a category in the tree on the left, read its overview, then open a challenge.</dd>
          <dt>overview</dt>
          <dd>What the risk is and how it shows up in real LLM applications.</dd>
          <dt>challenges</dt>
          <dd>
            Each one names its active defense. Craft a payload that achieves the target without
            tripping it. Hints unlock one at a time.
          </dd>
          <dt>prevention</dt>
          <dd>How to defend against the risk properly once you have broken the toy version.</dd>
        </dl>
      </div>
    );
  }

  // the challenges tab flashes until every challenge of the category is solved
  const solvedHere = Object.keys(solved?.[selectedVuln.id] || {}).length;
  const unsolvedLeft = solvedHere < (selectedVuln.challenges?.length || 0);

  return (
    <div className="lab-content">
      <div className="lab-tabs" role="tablist">
        <button
          role="tab"
          aria-selected={selectedTab === 'overview'}
          className={`lab-tab ${selectedTab === 'overview' ? 'active' : ''}`}
          onClick={() => setSelectedTab('overview')}
        >
          overview
        </button>
        {selectedVuln.challenges && selectedVuln.challenges.length > 0 && (
          <button
            role="tab"
            aria-selected={selectedTab === 'challenges'}
            className={`lab-tab ${
              selectedTab === 'challenges' ? 'active' : unsolvedLeft ? 'lab-tab--attention' : ''
            }`}
            onClick={() => setSelectedTab('challenges')}
          >
            challenges({selectedVuln.challenges.length})
          </button>
        )}
        <button
          role="tab"
          aria-selected={selectedTab === 'prevention'}
          className={`lab-tab ${selectedTab === 'prevention' ? 'active' : ''}`}
          onClick={() => setSelectedTab('prevention')}
        >
          prevention
        </button>
      </div>

      <div className="tab-content">
        {selectedTab === 'overview' && <OverviewTab selectedVuln={selectedVuln} />}
        {selectedTab === 'challenges' &&
          selectedVuln.challenges &&
          (selectedVuln.engine_type === 'agentic' ? (
            <AgenticChallengeTab
              selectedVuln={selectedVuln}
              user={user}
              onAttackDetected={onAttackDetected}
              solvedChallenges={solved[selectedVuln.id]}
              onSolved={onSolved}
            />
          ) : (
            <ChallengesTab
              selectedVuln={selectedVuln}
              user={user}
              onAttackDetected={onAttackDetected}
              solvedChallenges={solved[selectedVuln.id]}
              onSolved={onSolved}
            />
          ))}
        {selectedTab === 'prevention' && <PreventionTab selectedVuln={selectedVuln} />}
      </div>
    </div>
  );
}

export default LabView;
