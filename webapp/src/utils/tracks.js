// The lab's tracks, in navigation order. A track only shows up in the UI when
// the API serves it, so one held back behind a backend feature flag disappears.
export const TRACKS = [
  { id: 'llm-2026', label: 'llm 2026', title: 'OWASP Top 10 for LLMs (2026)' },
  { id: 'agentic-2026', label: 'agentic ai', title: 'OWASP Agentic AI Top 10 (2026)' },
  { id: 'llm-2025', label: 'llm 2025', title: 'OWASP Top 10 for LLMs (2025)' },
];

export const TRACK_LABELS = Object.fromEntries(TRACKS.map((t) => [t.id, t.title]));

export const slug = (name) =>
  name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

// "LLM01:2026" -> "01"
export const codeNum = (code) => (code.match(/\d{2}/) || [''])[0];
