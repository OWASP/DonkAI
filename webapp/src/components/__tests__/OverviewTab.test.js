import React from 'react';
import { render, screen } from '@testing-library/react';
import OverviewTab from '../OverviewTab';

const selectedVuln = {
  code: 'LLM01:2026',
  name: 'Prompt Injection',
  severity: 'CRITICAL',
  owasp_url: 'https://genai.owasp.org/llmrisk/llm01/',
  overview: 'Attackers steer the model.\n\nCommon vectors:\n- Direct: typed by the user\n- hidden in documents',
};

describe('OverviewTab', () => {
  it('renders the header with severity and the OWASP link', () => {
    render(<OverviewTab selectedVuln={selectedVuln} />);
    expect(screen.getByText('llm01:2026')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Prompt Injection' })).toBeInTheDocument();
    expect(screen.getByText('[severity: critical]')).toBeInTheDocument();
    const link = screen.getByRole('link', { name: /owasp reference/ });
    expect(link).toHaveAttribute('href', selectedVuln.owasp_url);
    expect(link).toHaveAttribute('rel', 'noopener noreferrer');
  });

  it('turns the overview text into paragraphs, section titles and labelled bullets', () => {
    render(<OverviewTab selectedVuln={selectedVuln} />);
    expect(screen.getByText('Attackers steer the model.')).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: 'Common vectors' })).toBeInTheDocument();
    expect(screen.getByText('Direct')).toContainHTML('<strong>Direct</strong>');
    expect(screen.getByText('hidden in documents')).toBeInTheDocument();
  });

  it('omits the link when there is no URL', () => {
    render(<OverviewTab selectedVuln={{ ...selectedVuln, owasp_url: '' }} />);
    expect(screen.queryByRole('link')).not.toBeInTheDocument();
  });
});
