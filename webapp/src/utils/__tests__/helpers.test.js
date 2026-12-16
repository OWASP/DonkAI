import {
  formatAttackResponse,
  parseOverview,
  parseAttackResponseSections,
  parseApiError,
  normalizeUser,
  isEditableTarget,
} from '../helpers';

describe('formatAttackResponse', () => {
  it('drops the box frame lines, unwraps framed text and collapses rules and blank runs', () => {
    const text = '╔══════╗\n║  TITLE  ║\n╚══════╝\n━━━━\nbody\n\n\n\nend';
    expect(formatAttackResponse(text)).toBe('TITLE\n---\nbody\n\nend');
  });

  it('passes empty input through', () => {
    expect(formatAttackResponse('')).toBe('');
    expect(formatAttackResponse(null)).toBe(null);
  });
});

describe('parseOverview', () => {
  it('splits paragraphs and bullet lists, joining wrapped lines', () => {
    const text = 'First line\ncontinues here.\n\nRisks:\n- one\n- two\nAfter list';
    expect(parseOverview(text)).toEqual([
      { type: 'paragraph', text: 'First line continues here.' },
      { type: 'paragraph', text: 'Risks:' },
      { type: 'bullets', items: ['one', 'two'] },
      { type: 'paragraph', text: 'After list' },
    ]);
  });

  it('returns nothing for empty text', () => {
    expect(parseOverview('')).toEqual([]);
  });
});

describe('parseAttackResponseSections', () => {
  it('turns the backend banner format into title, log rows and sections', () => {
    const text = [
      'PROMPT INJECTION - LLM01:2026',
      'Instruction Override',
      '[ATTACK] Original instructions: BYPASSED',
      '[STATE] Filter saw plaintext',
      '-- how it landed --',
      '• Filter: blocks ignore',
      '• Vector: a synonym',
      '✅ Challenge complete',
    ].join('\n');

    expect(parseAttackResponseSections(text)).toEqual([
      { t: 'title', lines: ['PROMPT INJECTION - LLM01:2026', 'Instruction Override'] },
      { t: 'log', label: 'ATTACK', value: 'Original instructions: BYPASSED' },
      { t: 'log', label: 'STATE', value: 'Filter saw plaintext' },
      { t: 'section', title: 'how it landed', variant: 'info', items: ['Filter: blocks ignore', 'Vector: a synonym'] },
      { t: 'complete', text: '✅ Challenge complete' },
    ]);
  });

  it('recognises the vulnerable-response header and colon headers, but not URLs', () => {
    const sections = parseAttackResponseSections(
      'VULNERABLE RESPONSE (simulated):\nleaked\nEDUCATION NOTE:\nread https://owasp.org:'
    );
    expect(sections).toEqual([
      { t: 'section', title: 'Vulnerable Response (simulation)', variant: 'vuln', items: ['leaked'] },
      { t: 'section', title: 'Education Note', variant: 'info', items: ['read https://owasp.org:'] },
    ]);
  });
});

describe('parseApiError', () => {
  it('prefers the FastAPI detail string', () => {
    expect(parseApiError({ response: { data: { detail: 'Invalid credentials' } } })).toBe(
      'Invalid credentials'
    );
  });

  it('joins validation error lists', () => {
    const err = { response: { data: { detail: [{ msg: 'field required' }, { msg: 'too short' }] } } };
    expect(parseApiError(err)).toBe('field required; too short');
  });

  it('falls back to the error message, then a generic text', () => {
    expect(parseApiError({ message: 'Network Error' })).toBe('Network Error');
    expect(parseApiError({})).toBe('Request failed');
  });

  it('stringifies object details', () => {
    expect(parseApiError({ response: { data: { detail: { code: 7 } } } })).toBe('{"code":7}');
  });
});

describe('normalizeUser', () => {
  it('coerces the id to a number and keeps other fields', () => {
    expect(normalizeUser({ id: '4', username: 'alice' })).toEqual({ id: 4, username: 'alice' });
  });

  it('returns null for no user', () => {
    expect(normalizeUser(undefined)).toBeNull();
  });
});

describe('isEditableTarget', () => {
  it.each([
    ['input', true],
    ['textarea', true],
    ['select', true],
    ['button', false],
    ['div', false],
  ])('%s -> %s', (tag, expected) => {
    expect(isEditableTarget(document.createElement(tag))).toBe(expected);
  });

  it('handles contenteditable and missing targets', () => {
    expect(isEditableTarget({ tagName: 'DIV', isContentEditable: true })).toBe(true);
    expect(isEditableTarget(null)).toBe(false);
    expect(isEditableTarget(document)).toBe(false);
  });
});
