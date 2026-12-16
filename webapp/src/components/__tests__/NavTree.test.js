import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import NavTree, { buildNavNodes, isFocusable } from '../NavTree';

const VULNS = [
  { id: 'a-01', framework: 'llm-2026', code: 'LLM01:2026', name: 'Prompt Injection', challenges: [{ id: 'c1' }, { id: 'c2' }] },
  { id: 'a-02', framework: 'llm-2026', code: 'LLM02:2026', name: 'Data Leak', challenges: [{ id: 'c1' }] },
  { id: 'b-01', framework: 'llm-2025', code: 'LLM01:2025', name: 'Prompt Injection', challenges: [{ id: 'c1' }] },
];

const build = (over = {}) =>
  buildNavNodes({
    view: 'lab',
    track: null,
    openTrack: 'llm-2026',
    openSections: { chat: false, lab: true },
    sessions: [],
    currentSession: null,
    vulnerabilities: VULNS,
    vulnLoading: false,
    vulnError: null,
    solved: {},
    selectedVuln: null,
    ...over,
  });

describe('buildNavNodes', () => {
  it('flattens the visible tree in order, with one track open', () => {
    expect(build().map((n) => n.key)).toEqual([
      'section:chat',
      'section:lab',
      'track:llm-2026',
      'cat:a-01',
      'cat:a-02',
      'track:llm-2025',
    ]);
  });

  it('lists sessions under an open chat section and nothing under a folded lab', () => {
    const nodes = build({
      openSections: { chat: true, lab: false },
      sessions: [{ id: 4, title: 'Chat 1' }],
    });
    expect(nodes.map((n) => n.key)).toEqual(['section:chat', 'new-chat', 'session:4', 'section:lab']);
    expect(nodes[0].meta).toBe('(1)');
  });

  it('counts solved challenges per track and per category', () => {
    const nodes = build({ solved: { 'a-01': { c1: true, c2: true }, 'a-02': { c1: true } } });
    const byKey = Object.fromEntries(nodes.map((n) => [n.key, n]));
    expect(byKey['track:llm-2026']).toMatchObject({ meta: '3/3', complete: true });
    expect(byKey['cat:a-01']).toMatchObject({ meta: '2/2', progress: 'complete', num: '01', label: 'prompt-injection' });
    expect(byKey['track:llm-2025']).toMatchObject({ meta: '0/1', complete: false });
  });

  it('hides tracks the API does not serve and shows loading as a non-focusable row', () => {
    const nodes = build({ vulnerabilities: [], vulnLoading: true });
    expect(nodes.map((n) => n.key)).toEqual(['section:chat', 'section:lab', 'info:loading']);
    expect(nodes.filter(isFocusable)).toHaveLength(2);
  });
});

describe('NavTree', () => {
  it('renders rows and reports clicks and deletes', () => {
    const onActivate = jest.fn();
    const onDeleteSession = jest.fn();
    const nodes = build({ openSections: { chat: true, lab: true }, sessions: [{ id: 4, title: 'Chat 1' }] });
    render(
      <NavTree
        nodes={nodes}
        cursorKey="cat:a-02"
        onActivate={onActivate}
        onCreateSession={jest.fn()}
        onDeleteSession={onDeleteSession}
        onDeleteAll={jest.fn()}
        canDeleteAll
      />
    );
    expect(screen.getByRole('button', { current: true })).toHaveTextContent('data-leak');
    expect(screen.getByRole('button', { name: /^llm 2026/ })).toHaveAttribute('aria-expanded', 'true');

    fireEvent.click(screen.getByRole('button', { name: /^llm 2025/ }));
    expect(onActivate).toHaveBeenCalledWith(expect.objectContaining({ key: 'track:llm-2025' }));

    fireEvent.click(screen.getByRole('button', { name: 'Delete Chat 1' }));
    expect(onDeleteSession).toHaveBeenCalledWith(4);
  });
});
