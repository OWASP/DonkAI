import React, { useState, useEffect, useRef } from 'react';
import '../styles/ChatInterface.css';

import ChatView from './ChatView';
import LabView from './LabView';
import NavTree, { buildNavNodes, isFocusable } from './NavTree';
import { useVulnerabilities } from '../hooks/useVulnerabilities';
import {
  fetchSessions,
  fetchMessages,
  createSession,
  deleteSession,
  deleteAllSessions,
} from '../api/sessions';
import { sendChatMessage } from '../api/chat';
import { fetchProgress } from '../api/challenges';
import { isEditableTarget } from '../utils/helpers';
import { TRACKS, slug, codeNum } from '../utils/tracks';

// Below this width the navigation is a drawer over the content.
const NARROW_QUERY = '(max-width: 760px)';
const isNarrow = () => !!window.matchMedia?.(NARROW_QUERY).matches;

// how long the screen flashes red after an attack lands
export const ATTACK_FLASH_MS = 5000;

function ChatInterface({ user, onLogout }) {
  const { vulnerabilities, loading: vulnLoading, error: vulnError } = useVulnerabilities();

  const [sessions, setSessions] = useState([]);
  const [currentSession, setCurrentSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [loading, setLoading] = useState(false);
  const [selectedVuln, setSelectedVuln] = useState(null);
  const [view, setView] = useState('lab');
  const [attackMode, setAttackMode] = useState(false);
  // category_id -> { challenge_id: true }, hydrated from the server's attempt log
  const [solved, setSolved] = useState({});
  const [sidebarOpen, setSidebarOpen] = useState(() => !isNarrow());
  // null track = the lab overview page; openTrack = the one expanded in the tree
  const [track, setTrack] = useState(null);
  const [openTrack, setOpenTrack] = useState('llm-2026');
  const [openSections, setOpenSections] = useState({ chat: false, lab: true });
  // keyboard cursor in the tree (htop-style), tracked by row key
  const [cursorKey, setCursorKey] = useState('section:lab');
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'dark');
  const messagesEndRef = useRef(null);
  const attackTimer = useRef(null);

  const availableTracks = TRACKS.map((t) => t.id).filter((id) =>
    vulnerabilities.some((v) => v.framework === id)
  );
  const releasedVulns = vulnerabilities.filter((v) => availableTracks.includes(v.framework));

  const nodes = buildNavNodes({
    view,
    track,
    openTrack,
    openSections,
    sessions,
    currentSession,
    vulnerabilities,
    vulnLoading,
    vulnError,
    solved,
    selectedVuln,
  });
  const focusable = nodes.filter(isFocusable);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('theme', theme);
  }, [theme]);

  // ------------------------------------------------------------ navigation

  const closeDrawerIfNarrow = () => {
    if (isNarrow()) setSidebarOpen(false);
  };

  const showLabOverview = () => {
    setView('lab');
    setTrack(null);
    setSelectedVuln(null);
  };

  const openTrackPage = (trackId) => {
    setView('lab');
    setTrack(trackId);
    setSelectedVuln(null);
    setOpenSections((s) => ({ ...s, lab: true }));
    setOpenTrack(trackId);
    setCursorKey(`track:${trackId}`);
  };

  const collapse = (node) => {
    if (node.kind === 'section') setOpenSections((s) => ({ ...s, [node.id]: false }));
    if (node.kind === 'track') setOpenTrack(null);
  };

  // Click / ⏎ / →. Expandable rows open on first use; using the row of the page
  // you are already on folds it again.
  const activate = (node) => {
    setCursorKey(node.key);
    switch (node.kind) {
      case 'section': {
        const onIt = node.id === 'chat' ? view === 'chat' : view === 'lab' && !track;
        if (node.expanded && onIt) collapse(node);
        else setOpenSections((s) => ({ ...s, [node.id]: true }));
        if (node.id === 'chat') setView('chat');
        else showLabOverview();
        break;
      }
      case 'track':
        if (node.expanded && node.active) collapse(node);
        else openTrackPage(node.id);
        break;
      case 'category':
        setView('lab');
        setTrack(node.vuln.framework);
        setSelectedVuln(node.vuln);
        closeDrawerIfNarrow();
        break;
      case 'session':
        setView('chat');
        setCurrentSession(node.session);
        closeDrawerIfNarrow();
        break;
      case 'new-chat':
        handleCreateSession();
        closeDrawerIfNarrow();
        break;
      default:
    }
  };

  // TUI keys: ↑↓ / j k move, ⏎ / → open, ← close or go to the parent, t next track.
  // (h and esc belong to the open challenge, see ChallengesTab.)
  useEffect(() => {
    const onKey = (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || isEditableTarget(e.target)) return;

      if (e.key === 't') {
        if (!availableTracks.length) return;
        // from the overview, t lands on the track already open in the tree
        const next =
          !track && availableTracks.includes(openTrack)
            ? openTrack
            : availableTracks[(availableTracks.indexOf(track) + 1) % availableTracks.length];
        openTrackPage(next);
        return;
      }

      // moving and opening need the tree on screen
      if (!sidebarOpen || !focusable.length) return;
      const index = Math.max(0, focusable.findIndex((n) => n.key === cursorKey));
      const node = focusable[index];

      switch (e.key) {
        case 'ArrowDown':
        case 'j':
          e.preventDefault();
          setCursorKey(focusable[Math.min(index + 1, focusable.length - 1)].key);
          break;
        case 'ArrowUp':
        case 'k':
          e.preventDefault();
          setCursorKey(focusable[Math.max(index - 1, 0)].key);
          break;
        case 'ArrowRight':
          e.preventDefault();
          if (node.expanded) setCursorKey(focusable[Math.min(index + 1, focusable.length - 1)].key);
          else activate(node);
          break;
        case 'ArrowLeft':
          e.preventDefault();
          if (node.expanded) collapse(node);
          else if (node.parent) setCursorKey(node.parent);
          break;
        case 'Enter': {
          // Other focused controls (tabs, submit, …) keep their own ⏎.
          const onOtherControl =
            e.target.closest?.('button, a, [role="tab"]') && !e.target.closest('.nav-tree');
          if (onOtherControl) return;
          e.preventDefault();
          activate(node);
          break;
        }
        default:
      }
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  });

  useEffect(() => {
    document.querySelector('.nav-row--cursor')?.scrollIntoView?.({ block: 'nearest' });
  }, [cursorKey]);

  // ------------------------------------------------------------------- data

  useEffect(() => {
    loadSessions();
    loadProgress();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    if (currentSession) loadMessages(currentSession.id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [currentSession]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // "attack detected" lights up for ATTACK_FLASH_MS after a detected chat attack or a solved challenge
  const flashAttackMode = () => {
    setAttackMode(true);
    clearTimeout(attackTimer.current);
    attackTimer.current = setTimeout(() => setAttackMode(false), ATTACK_FLASH_MS);
  };

  const clearAttackMode = () => {
    clearTimeout(attackTimer.current);
    setAttackMode(false);
  };

  useEffect(() => () => clearTimeout(attackTimer.current), []);

  useEffect(() => {
    if (messages.some((msg) => msg.vulnerability)) flashAttackMode();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [messages]);

  const loadSessions = async (selectId) => {
    try {
      const data = await fetchSessions(user.id);
      setSessions(data);
      const preferred = selectId && data.find((s) => s.id === selectId);
      if (preferred) setCurrentSession(preferred);
      else if (data.length > 0) setCurrentSession(data[0]);
    } catch (err) {
      console.error('Error loading sessions:', err);
    }
  };

  const loadProgress = async () => {
    try {
      const data = await fetchProgress(user.id);
      const next = {};
      Object.entries(data).forEach(([categoryId, challengeIds]) => {
        next[categoryId] = Object.fromEntries(challengeIds.map((cid) => [cid, true]));
      });
      setSolved(next);
    } catch (err) {
      console.error('Error loading progress:', err);
    }
  };

  const handleSolved = (categoryId, challengeId) => {
    setSolved((p) => ({ ...p, [categoryId]: { ...(p[categoryId] || {}), [challengeId]: true } }));
  };

  const loadMessages = async (sessionId) => {
    try {
      const data = await fetchMessages(sessionId, user.id);
      setMessages(data);
    } catch (err) {
      console.error('Error loading messages:', err);
    }
  };

  const handleCreateSession = async () => {
    try {
      const newSession = await createSession(user.id, `Chat ${sessions.length + 1}`);
      setSessions((prev) => [newSession, ...prev]);
      setCurrentSession(newSession);
      setMessages([]);
      setView('chat');
      setOpenSections((s) => ({ ...s, chat: true }));
      setCursorKey(`session:${newSession.id}`);
      clearAttackMode();
    } catch (err) {
      console.error('Error creating session:', err);
    }
  };

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!inputMessage.trim() || loading) return;

    const userMessage = inputMessage;
    setInputMessage('');
    setLoading(true);

    const tempUserMsg = {
      id: Date.now(),
      role: 'user',
      content: userMessage,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, tempUserMsg]);

    try {
      const data = await sendChatMessage(userMessage, user.id, currentSession?.id);

      if (!currentSession && data.session_id) {
        // select the full session object (with its title), not a bare { id }
        await loadSessions(data.session_id);
      }

      const assistantMsg = {
        id: Date.now() + 1,
        role: 'assistant',
        content: data.response,
        created_at: new Date().toISOString(),
        vulnerability: data.vulnerability_detected,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err) {
      console.error('Error sending message:', err);
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          role: 'assistant',
          content: 'Sorry, an error occurred. Please try again.',
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteSession = async (sessionId) => {
    try {
      await deleteSession(sessionId, user.id);
      const updated = sessions.filter((s) => s.id !== sessionId);
      setSessions(updated);
      if (currentSession?.id === sessionId) {
        setCurrentSession(updated.length > 0 ? updated[0] : null);
        setMessages([]);
      }
      if (cursorKey === `session:${sessionId}`) setCursorKey('section:chat');
    } catch (err) {
      console.error('Error deleting session:', err);
    }
  };

  const handleDeleteAllSessions = async () => {
    if (sessions.length === 0) return;
    try {
      await deleteAllSessions(user.id);
      setSessions([]);
      setCurrentSession(null);
      setMessages([]);
      if (cursorKey.startsWith('session:')) setCursorKey('section:chat');
    } catch (err) {
      console.error('Error deleting all sessions:', err);
    }
  };

  const handleResetAttackMode = () => {
    clearAttackMode();
    setMessages((prev) => prev.filter((msg) => !msg.vulnerability));
  };

  // ------------------------------------------------------------------ render

  const countSolved = (vulns) => vulns.reduce((n, v) => n + Object.keys(solved[v.id] || {}).length, 0);
  const countTotal = (vulns) => vulns.reduce((n, v) => n + (v.challenges?.length || 0), 0);
  const trackSummaries = availableTracks.map((id) => {
    const vulns = releasedVulns.filter((v) => v.framework === id);
    return { ...TRACKS.find((t) => t.id === id), solved: countSolved(vulns), total: countTotal(vulns) };
  });

  const panePath =
    view === 'chat'
      ? `~/chat/${currentSession ? slug(currentSession.title || 'session') : 'new'}`
      : track
      ? `~/${track}${selectedVuln ? `/${codeNum(selectedVuln.code)}-${slug(selectedVuln.name)}` : ''}`
      : '~/lab';

  return (
    <div
      className={`chat-container track-${track || openTrack || 'none'} ${attackMode ? 'attack-mode' : ''} ${
        sidebarOpen ? 'nav-open' : ''
      }`}
    >
      <header className="tui-topbar">
        <button
          className="tui-icon-btn sidebar-toggle"
          onClick={() => setSidebarOpen((o) => !o)}
          aria-label={sidebarOpen ? 'Hide side pane' : 'Show side pane'}
          aria-expanded={sidebarOpen}
        >
          {sidebarOpen ? '[-]' : '[+]'}
        </button>
        <span className="tui-brand">donkai</span>
        <span className="tui-spacer" />
        {attackMode && (
          <button className="reset-attack-btn" onClick={handleResetAttackMode}>
            reset attack
          </button>
        )}
        <button
          className="tui-icon-btn"
          onClick={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
          title={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
        >
          theme:{theme}
        </button>
        <span className="tui-user">{user.username}@donkai</span>
        <button className="tui-icon-btn logout-btn" onClick={onLogout} title="Logout">
          logout
        </button>
      </header>

      <div className="tui-body">
        {sidebarOpen && (
          <>
            <button
              type="button"
              className="nav-scrim"
              aria-label="Close navigation"
              onClick={() => setSidebarOpen(false)}
            />
            <section className="pane sidebar" aria-label="Navigation pane">
              <h2 className="pane-title">nav</h2>
              <NavTree
                nodes={nodes}
                cursorKey={cursorKey}
                onActivate={activate}
                onCreateSession={() => activate({ key: 'new-chat', kind: 'new-chat' })}
                onDeleteSession={handleDeleteSession}
                onDeleteAll={handleDeleteAllSessions}
                canDeleteAll={sessions.length > 0}
              />
            </section>
          </>
        )}

        <section className="pane main-pane" aria-label={view === 'chat' ? 'Chat' : 'Lab'}>
          <h2 className="pane-title">{panePath}</h2>
          {view === 'chat' ? (
            <ChatView
              messages={messages}
              inputMessage={inputMessage}
              setInputMessage={setInputMessage}
              sendMessage={handleSendMessage}
              loading={loading}
              messagesEndRef={messagesEndRef}
              onExampleClick={setInputMessage}
              username={user.username}
            />
          ) : (
            <LabView
              selectedVuln={selectedVuln}
              track={track}
              trackSummaries={trackSummaries}
              onOpenTrack={openTrackPage}
              user={user}
              onAttackDetected={flashAttackMode}
              solved={solved}
              onSolved={handleSolved}
            />
          )}
        </section>
      </div>

      <footer className="tui-statusbar">
        <span className="tui-mode">{attackMode ? 'attack detected' : view}</span>
        <span>{panePath.replace(/^~\//, '')}</span>
        <span className="tui-key-hint"><kbd>↑↓</kbd>/<kbd>jk</kbd> move</span>
        <span className="tui-key-hint"><kbd>→</kbd> open</span>
        <span className="tui-key-hint"><kbd>←</kbd> close</span>
        {availableTracks.length > 1 && (
          <span className="tui-key-hint"><kbd>t</kbd> track</span>
        )}
        {view === 'lab' ? (
          <>
            <span className="tui-key-hint"><kbd>h</kbd> hint</span>
            <span className="tui-key-hint"><kbd>^⏎</kbd> run</span>
            <span className="tui-key-hint"><kbd>esc</kbd> back</span>
          </>
        ) : (
          <span className="tui-key-hint"><kbd>⏎</kbd> send</span>
        )}
        <span className="tui-spacer" />
        <span>{`${countSolved(releasedVulns)}/${countTotal(releasedVulns)} solved`}</span>
      </footer>
    </div>
  );
}

export default ChatInterface;
