import React from 'react';
import { render, screen, fireEvent, within } from '@testing-library/react';
import ChatInterface from '../ChatInterface';
import { useVulnerabilities } from '../../hooks/useVulnerabilities';
import { fetchSessions, fetchMessages } from '../../api/sessions';
import { fetchProgress } from '../../api/challenges';

jest.mock('../../hooks/useVulnerabilities');
jest.mock('../../api/sessions');
jest.mock('../../api/chat');
jest.mock('../../api/challenges');

const category = (id, framework, code, name) => ({
  id,
  framework,
  code,
  name,
  engine_type: 'regex',
  overview: '',
  challenges: [],
});

const VULNS = [
  category('llm26-01', 'llm-2026', 'LLM01:2026', 'Prompt Injection'),
  category('llm26-02', 'llm-2026', 'LLM02:2026', 'Sensitive Information Disclosure'),
  category('llm26-03', 'llm-2026', 'LLM03:2026', 'Excessive Agency'),
  category('llm25-01', 'llm-2025', 'LLM01:2025', 'Prompt Injection'),
];

const key = (k) => fireEvent.keyDown(document.body, { key: k });
const cursorRow = () => screen.getByRole('button', { current: true });
const cursorIs = (text) => expect(within(cursorRow()).getByText(text)).toBeInTheDocument();
const paneTitle = () => screen.getByRole('heading', { name: /^~\// }).textContent;
const tree = () => screen.getByRole('navigation', { name: 'Navigation' });
const trackNode = (label) => within(tree()).getByRole('button', { name: new RegExp(`^${label}`) });

async function renderLab() {
  render(<ChatInterface user={{ id: 1, username: 'alice' }} onLogout={jest.fn()} />);
  await screen.findByText('prompt-injection');
}

describe('ChatInterface navigation tree', () => {
  beforeEach(() => {
    // CRA's jest config resets mocks before every test: set implementations here.
    useVulnerabilities.mockReturnValue({ vulnerabilities: VULNS, loading: false, error: null });
    fetchSessions.mockResolvedValue([]);
    fetchMessages.mockResolvedValue([]);
    fetchProgress.mockResolvedValue({});
  });

  it('starts on the lab overview with the first track open in the tree', async () => {
    await renderLab();
    expect(paneTitle()).toBe('~/lab');
    cursorIs('lab');
    expect(trackNode('llm 2026')).toHaveAttribute('aria-expanded', 'true');
    expect(trackNode('llm 2025')).toHaveAttribute('aria-expanded', 'false');
    // only the open track lists its categories
    expect(screen.getAllByText('prompt-injection')).toHaveLength(1);
  });

  it('moves the cursor with j/k and the arrow keys, clamped to the tree', async () => {
    await renderLab();
    key('j');
    cursorIs('llm 2026');
    key('ArrowDown');
    cursorIs('prompt-injection');
    key('j');
    key('j');
    key('j');
    cursorIs('llm 2025');
    key('j'); // already on the last row
    cursorIs('llm 2025');

    key('k');
    cursorIs('excessive-agency');
    for (let i = 0; i < 10; i += 1) key('ArrowUp');
    cursorIs('chat');
  });

  it('opens the category under the cursor with enter', async () => {
    await renderLab();
    key('j');
    key('j');
    key('j');
    key('Enter');
    expect(paneTitle()).toBe('~/llm-2026/02-sensitive-information-disclosure');
  });

  it('opens a track with → (one at a time) and folds it with ←', async () => {
    await renderLab();
    for (let i = 0; i < 5; i += 1) key('j');
    cursorIs('llm 2025');

    key('ArrowRight');
    expect(paneTitle()).toBe('~/llm-2025');
    expect(trackNode('llm 2025')).toHaveAttribute('aria-expanded', 'true');
    expect(trackNode('llm 2026')).toHaveAttribute('aria-expanded', 'false');

    key('ArrowRight'); // already open: step into it
    cursorIs('prompt-injection');
    key('ArrowLeft'); // a leaf: back to its track
    cursorIs('llm 2025');
    key('ArrowLeft');
    expect(trackNode('llm 2025')).toHaveAttribute('aria-expanded', 'false');
    key('ArrowLeft'); // folded: up to the lab section
    cursorIs('lab');
  });

  it('opens and folds sections and tracks by clicking', async () => {
    await renderLab();
    fireEvent.click(trackNode('llm 2025'));
    expect(paneTitle()).toBe('~/llm-2025');
    fireEvent.click(trackNode('llm 2025')); // the page you are on: fold it
    expect(trackNode('llm 2025')).toHaveAttribute('aria-expanded', 'false');

    fireEvent.click(screen.getByRole('button', { name: /^chat/ }));
    expect(screen.getByRole('button', { name: '+ new chat' })).toBeInTheDocument();
    expect(paneTitle()).toBe('~/chat/new');

    fireEvent.click(screen.getByRole('button', { name: /^lab/ }));
    expect(paneTitle()).toBe('~/lab');
    fireEvent.click(screen.getByRole('button', { name: /^lab/ }));
    expect(within(tree()).queryByRole('button', { name: /^llm 2026/ })).not.toBeInTheDocument();
  });

  it('opens a track from the lab overview', async () => {
    await renderLab();
    fireEvent.click(screen.getByRole('button', { name: /OWASP Top 10 for LLMs \(2025\)/ }));
    expect(paneTitle()).toBe('~/llm-2025');
    cursorIs('llm 2025');
  });

  it('cycles tracks with t', async () => {
    await renderLab();
    key('t'); // from the overview: the track already open in the tree
    expect(paneTitle()).toBe('~/llm-2026');
    key('t');
    expect(paneTitle()).toBe('~/llm-2025');
    cursorIs('llm 2025');
    key('t');
    expect(paneTitle()).toBe('~/llm-2026');
  });

  it('ignores shortcuts while typing', async () => {
    await renderLab();
    fireEvent.click(screen.getByRole('button', { name: /^chat/ }));
    const input = screen.getByRole('textbox');
    fireEvent.keyDown(input, { key: 't' });
    fireEvent.keyDown(input, { key: 'j' });
    expect(paneTitle()).toBe('~/chat/new');
    cursorIs('chat');
  });

  it('does not move or open rows while the tree is hidden', async () => {
    await renderLab();
    fireEvent.click(screen.getByRole('button', { name: 'Hide side pane' }));
    key('j');
    key('Enter');
    expect(paneTitle()).toBe('~/lab');
    key('t'); // switching track needs no tree
    expect(paneTitle()).toBe('~/llm-2026');
  });

  it('shows the key hints in the status bar', async () => {
    await renderLab();
    const bar = screen.getByRole('contentinfo');
    for (const hint of ['move', 'open', 'close', 'hint', 'track', 'run', 'back']) {
      expect(within(bar).getByText(new RegExp(hint))).toBeInTheDocument();
    }
  });
});
