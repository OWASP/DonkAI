import React from 'react';
import { TRACKS, slug, codeNum } from '../utils/tracks';

/*
 * The left navigation tree:
 *
 *   ▸ chat              (3)
 *   ▾ lab
 *     ▾ llm 2026       4/17
 *         01 prompt-injection   1/2
 *         …
 *     ▸ llm 2025       0/15
 *
 * buildNavNodes() flattens the visible tree into rows (with a depth for the
 * indent). The same list drives rendering and keyboard navigation, so the two
 * can't drift apart. Only one track is open at a time.
 */

const solvedIn = (solved, vuln) => Object.keys(solved[vuln.id] || {}).length;
const totalIn = (vuln) => vuln.challenges?.length || 0;

export function buildNavNodes({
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
}) {
  const nodes = [];
  const available = TRACKS.filter((t) => vulnerabilities.some((v) => v.framework === t.id));

  nodes.push({
    key: 'section:chat',
    kind: 'section',
    id: 'chat',
    depth: 0,
    label: 'chat',
    meta: sessions.length ? `(${sessions.length})` : '',
    expanded: openSections.chat,
    active: view === 'chat',
  });
  if (openSections.chat) {
    nodes.push({ key: 'new-chat', kind: 'new-chat', depth: 1, parent: 'section:chat' });
    sessions.forEach((session) =>
      nodes.push({
        key: `session:${session.id}`,
        kind: 'session',
        depth: 1,
        parent: 'section:chat',
        label: session.title,
        session,
        active: view === 'chat' && currentSession?.id === session.id,
      })
    );
  }

  nodes.push({
    key: 'section:lab',
    kind: 'section',
    id: 'lab',
    depth: 0,
    label: 'lab',
    expanded: openSections.lab,
    active: view === 'lab' && !track,
  });
  if (openSections.lab) {
    if (vulnLoading) nodes.push({ key: 'info:loading', kind: 'info', depth: 1, label: 'loading…' });
    if (vulnError) nodes.push({ key: 'info:error', kind: 'info', depth: 1, label: `error: ${vulnError}`, error: true });

    available.forEach((t) => {
      const categories = vulnerabilities.filter((v) => v.framework === t.id);
      const done = categories.reduce((n, v) => n + solvedIn(solved, v), 0);
      const total = categories.reduce((n, v) => n + totalIn(v), 0);
      nodes.push({
        key: `track:${t.id}`,
        kind: 'track',
        id: t.id,
        depth: 1,
        parent: 'section:lab',
        label: t.label,
        meta: `${done}/${total}`,
        complete: total > 0 && done >= total,
        expanded: openTrack === t.id,
        active: view === 'lab' && track === t.id && !selectedVuln,
      });
      if (openTrack !== t.id) return;
      categories.forEach((vuln) => {
        const n = solvedIn(solved, vuln);
        const total = totalIn(vuln);
        nodes.push({
          key: `cat:${vuln.id}`,
          kind: 'category',
          depth: 2,
          parent: `track:${t.id}`,
          num: codeNum(vuln.code),
          label: slug(vuln.name),
          title: `${vuln.code}: ${vuln.name}`,
          meta: `${n}/${total}`,
          progress: total > 0 && n >= total ? 'complete' : n > 0 ? 'partial' : '',
          vuln,
          active: view === 'lab' && selectedVuln?.id === vuln.id,
        });
      });
    });
  }
  return nodes;
}

export const isFocusable = (node) => node.kind !== 'info';

function NavTree({ nodes, cursorKey, onActivate, onCreateSession, onDeleteSession, onDeleteAll, canDeleteAll }) {
  return (
    <nav className="nav-tree" aria-label="Navigation">
      {nodes.map((node) => {
        const isCursor = node.key === cursorKey;
        const rowClass = [
          'nav-row',
          `nav-${node.kind}`,
          `nav-depth-${node.depth}`,
          node.active ? 'active' : '',
          isCursor ? 'nav-row--cursor' : '',
          node.progress ? `nav-row--${node.progress}` : '',
          node.complete ? 'nav-row--complete' : '',
        ]
          .filter(Boolean)
          .join(' ');
        const cursor = <span className="tui-cursor" aria-hidden="true">{isCursor ? '>' : ''}</span>;
        const twisty =
          node.expanded === undefined ? null : (
            <span className="nav-twisty" aria-hidden="true">{node.expanded ? '▾' : '▸'}</span>
          );

        if (node.kind === 'info') {
          return (
            <div key={node.key} className={`${rowClass} ${node.error ? 'nav-info--error' : ''}`}>
              {node.label}
            </div>
          );
        }

        if (node.kind === 'new-chat') {
          return (
            <div key={node.key} className={rowClass}>
              {cursor}
              <button
                type="button"
                className="new-chat-btn"
                onClick={onCreateSession}
                aria-current={isCursor ? 'true' : undefined}
              >
                + new chat
              </button>
              {canDeleteAll && (
                <button type="button" className="delete-all-btn" onClick={onDeleteAll}>
                  delete all
                </button>
              )}
            </div>
          );
        }

        const button = (
          <button
            type="button"
            className="nav-btn"
            onClick={() => onActivate(node)}
            aria-expanded={node.expanded}
            aria-current={isCursor ? 'true' : undefined}
            title={node.title}
          >
            {cursor}
            {twisty}
            {node.num && <span className="nav-num">{node.num}</span>}
            <span className="nav-label">{node.label}</span>
            {node.meta && <span className="nav-meta">{node.meta}</span>}
          </button>
        );

        if (node.kind === 'session') {
          return (
            <div key={node.key} className={rowClass}>
              {button}
              <button
                type="button"
                className="delete-session-btn"
                onClick={() => onDeleteSession(node.session.id)}
                title="Delete chat"
                aria-label={`Delete ${node.label}`}
              >
                x
              </button>
            </div>
          );
        }

        return (
          <div key={node.key} className={rowClass}>
            {button}
          </div>
        );
      })}
    </nav>
  );
}

export default NavTree;
