import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import LabView from '../LabView';

jest.mock('../ChallengesTab', () => () => <div>regex challenges</div>);
jest.mock('../AgenticChallengeTab', () => () => <div>agentic challenges</div>);

const vuln = (engine_type) => ({
  id: 'x-01',
  code: 'LLM01:2026',
  name: 'Prompt Injection',
  severity: 'HIGH',
  overview: 'What it is.',
  engine_type,
  prevention: { strategies: [{ category: 'Do', measures: ['validate input'] }] },
  challenges: [{ id: 'c1' }],
});

const renderLab = (selectedVuln, track = 'llm-2026') =>
  render(
    <LabView
      selectedVuln={selectedVuln}
      track={track}
      user={{ id: 1 }}
      onAttackDetected={jest.fn()}
      solved={{}}
      onSolved={jest.fn()}
    />
  );

describe('LabView', () => {
  it('shows the track welcome page when no category is selected', () => {
    renderLab(null, 'llm-2025');
    expect(screen.getByRole('heading', { name: 'OWASP Top 10 for LLMs (2025)' })).toBeInTheDocument();
  });

  it('shows every track with its progress on the lab overview', () => {
    const onOpenTrack = jest.fn();
    render(
      <LabView
        selectedVuln={null}
        track={null}
        trackSummaries={[
          { id: 'llm-2026', label: 'llm 2026', title: 'OWASP Top 10 for LLMs (2026)', solved: 5, total: 20 },
          { id: 'llm-2025', label: 'llm 2025', title: 'OWASP Top 10 for LLMs (2025)', solved: 0, total: 15 },
        ]}
        onOpenTrack={onOpenTrack}
        user={{ id: 1 }}
        solved={{}}
      />
    );
    expect(screen.getByRole('heading', { name: 'lab' })).toBeInTheDocument();
    expect(screen.getByText('5/20 solved')).toBeInTheDocument();
    expect(screen.getByText('0/15 solved')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /OWASP Top 10 for LLMs \(2025\)/ }));
    expect(onOpenTrack).toHaveBeenCalledWith('llm-2025');
  });

  it('opens on the overview and switches tabs', () => {
    renderLab(vuln('regex'));
    expect(screen.getByRole('tab', { name: 'overview' })).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByText('What it is.')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: 'challenges(1)' }));
    expect(screen.getByText('regex challenges')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('tab', { name: 'prevention' }));
    expect(screen.getByText('validate input')).toBeInTheDocument();
  });

  it('flashes the challenges tab until every challenge is solved', () => {
    const v = { ...vuln('regex'), challenges: [{ id: 'c1' }, { id: 'c2' }] };
    const props = { selectedVuln: v, track: 'llm-2026', user: { id: 1 }, onSolved: jest.fn() };
    const { rerender } = render(<LabView {...props} solved={{ 'x-01': { c1: true } }} />);
    const tab = screen.getByRole('tab', { name: 'challenges(2)' });
    expect(tab).toHaveClass('lab-tab--attention');

    // opened: it is the current tab, no need to call for attention
    fireEvent.click(tab);
    expect(tab).not.toHaveClass('lab-tab--attention');
    fireEvent.click(screen.getByRole('tab', { name: 'overview' }));
    expect(tab).toHaveClass('lab-tab--attention');

    rerender(<LabView {...props} solved={{ 'x-01': { c1: true, c2: true } }} />);
    expect(tab).not.toHaveClass('lab-tab--attention');
  });

  it('uses the turn-by-turn tab for agentic categories', () => {
    renderLab(vuln('agentic'));
    fireEvent.click(screen.getByRole('tab', { name: 'challenges(1)' }));
    expect(screen.getByText('agentic challenges')).toBeInTheDocument();
  });

  it('hides the challenges tab for a category without challenges', () => {
    renderLab({ ...vuln('regex'), challenges: [] });
    expect(screen.queryByRole('tab', { name: /challenges/ })).not.toBeInTheDocument();
  });
});
