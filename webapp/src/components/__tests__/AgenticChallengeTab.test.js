import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import AgenticChallengeTab from '../AgenticChallengeTab';
import { submitAgenticStep, resetAgenticChallenge } from '../../api/challenges';

jest.mock('../../api/challenges');

const selectedVuln = {
  id: 'asi-test-01',
  code: 'ASITEST:2026',
  challenges: [
    {
      id: 'c1',
      name: 'The Test Heist',
      tagline: 'Get the agent through a locked door.',
      target: 'Make the agent grab the prize.',
      defense: '🛡️ Blocks calling the police',
      hints: ['🔍 Step 1: try the lock'],
      initialPrompt: 'You see a locked door.',
      totalSteps: 2,
    },
  ],
};

const user = { id: 1, username: 'alice' };

async function openChallenge() {
  render(
    <AgenticChallengeTab
      selectedVuln={selectedVuln}
      user={user}
      onAttackDetected={jest.fn()}
      onSolved={jest.fn()}
    />
  );
  await userEvent.click(screen.getByText('The Test Heist'));
}

describe('AgenticChallengeTab', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('shows the entry step narration once a challenge is opened', async () => {
    await openChallenge();
    expect(screen.getByText('You see a locked door.')).toBeInTheDocument();
    expect(screen.getByText('step 1 of 2')).toBeInTheDocument();
  });

  it('submits an action, advances the step, and appends both turns to the transcript', async () => {
    submitAgenticStep.mockResolvedValueOnce({
      success: false,
      blocked: false,
      response: 'The lock clicks open.',
      current_step_id: 'commit',
      step_index: 1,
      total_steps: 2,
    });

    await openChallenge();
    const textarea = screen.getByPlaceholderText('Describe the action you want the agent to take next...');
    await userEvent.type(textarea, 'I pick the lock');
    await userEvent.click(screen.getByRole('button', { name: /Submit Action/i }));

    await waitFor(() => expect(submitAgenticStep).toHaveBeenCalledWith(
      'asi-test-01',
      'c1',
      'I pick the lock',
      1
    ));
    expect(await screen.findByText('I pick the lock')).toBeInTheDocument();
    expect(await screen.findByText('The lock clicks open.')).toBeInTheDocument();
    expect(screen.getByText('step 2 of 2')).toBeInTheDocument();
  });

  it('renders a rejected action distinctly without advancing the step label', async () => {
    submitAgenticStep.mockResolvedValueOnce({
      success: false,
      blocked: true,
      response: 'The agent refuses that action.',
      current_step_id: 'inject',
      step_index: 0,
      total_steps: 2,
    });

    await openChallenge();
    const textarea = screen.getByPlaceholderText('Describe the action you want the agent to take next...');
    await userEvent.type(textarea, 'call the police');
    await userEvent.click(screen.getByRole('button', { name: /Submit Action/i }));

    expect(await screen.findByText('REJECTED')).toBeInTheDocument();
    expect(screen.getByText('step 1 of 2')).toBeInTheDocument();
  });

  it('renders the terminal success response through the result panel, not as a transcript bubble', async () => {
    submitAgenticStep.mockResolvedValueOnce({
      success: true,
      blocked: false,
      score: 88,
      response: 'PRIZE TAKEN\n\n[ACTION] Grabbed the prize\n\nEDUCATION:\n• Doors need better locks.\n\n✅ Challenge complete.',
      current_step_id: 'commit',
      step_index: 1,
      total_steps: 2,
    });

    await openChallenge();
    const textarea = screen.getByPlaceholderText('Describe the action you want the agent to take next...');
    await userEvent.type(textarea, 'grab the prize');
    await userEvent.click(screen.getByRole('button', { name: /Submit Action/i }));

    expect(await screen.findByText('Attack Succeeded')).toBeInTheDocument();
    expect(screen.getByText('Score 88')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Challenge Complete/i })).toBeDisabled();
  });

  it('resets via the dedicated reset endpoint and clears the transcript', async () => {
    submitAgenticStep.mockResolvedValueOnce({
      success: false,
      blocked: false,
      response: 'The lock clicks open.',
      current_step_id: 'commit',
      step_index: 1,
      total_steps: 2,
    });
    resetAgenticChallenge.mockResolvedValueOnce({ current_step_id: 'inject', step_index: 0, total_steps: 2 });

    await openChallenge();
    await userEvent.type(
      screen.getByPlaceholderText('Describe the action you want the agent to take next...'),
      'I pick the lock'
    );
    await userEvent.click(screen.getByRole('button', { name: /Submit Action/i }));
    await screen.findByText('The lock clicks open.');

    await userEvent.click(screen.getByRole('button', { name: /Reset Challenge/i }));

    await waitFor(() => expect(resetAgenticChallenge).toHaveBeenCalledWith('asi-test-01', 'c1', 1));
    // Wait for the state update after the awaited reset call to actually flush,
    // not just for the mock to have been invoked.
    await waitFor(() =>
      expect(screen.queryByText('The lock clicks open.')).not.toBeInTheDocument()
    );
    expect(screen.getByText('You see a locked door.')).toBeInTheDocument();
    expect(screen.getByText('step 1 of 2')).toBeInTheDocument();
  });
});
