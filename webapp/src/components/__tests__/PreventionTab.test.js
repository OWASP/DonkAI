import React from 'react';
import { render, screen } from '@testing-library/react';
import PreventionTab from '../PreventionTab';

describe('PreventionTab', () => {
  it('lists strategies, labels measures and flags the do-not lists', () => {
    render(
      <PreventionTab
        selectedVuln={{
          prevention: {
            strategies: [
              { category: 'Input handling', measures: ['Separate channels: keep data apart', 'log everything'] },
              { category: 'What NOT to do', measures: ['trust a blocklist'] },
            ],
          },
        }}
      />
    );
    expect(screen.getByText('2 sections')).toBeInTheDocument();
    expect(screen.getByText('Separate channels')).toContainHTML('<strong>Separate channels</strong>');
    expect(screen.getByText('log everything')).toBeInTheDocument();
    expect(screen.getAllByText('✗')).toHaveLength(1);
    expect(screen.getAllByText('-')).toHaveLength(2);
  });

  it('says so when there is nothing to show', () => {
    render(<PreventionTab selectedVuln={{}} />);
    expect(screen.getByText('No prevention strategies available.')).toBeInTheDocument();
  });
});
