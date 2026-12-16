import client from '../client';
import { login, register } from '../auth';
import { sendChatMessage } from '../chat';
import {
  fetchSessions,
  fetchMessages,
  createSession,
  deleteSession,
  deleteAllSessions,
} from '../sessions';
import {
  submitChallengeAttempt,
  fetchChallengeHistory,
  submitAgenticStep,
  resetAgenticChallenge,
  fetchProgress,
} from '../challenges';
import { fetchVulnerabilities } from '../vulnerabilities';

jest.mock('../client', () => ({ get: jest.fn(), post: jest.fn(), delete: jest.fn() }));

beforeEach(() => {
  client.get.mockResolvedValue({ data: {} });
  client.post.mockResolvedValue({ data: {} });
  client.delete.mockResolvedValue({ data: {} });
});

describe('auth', () => {
  it('posts credentials and returns the body', async () => {
    client.post.mockResolvedValue({ data: { token: 't' } });
    await expect(login('alice', 'pw')).resolves.toEqual({ token: 't' });
    expect(client.post).toHaveBeenCalledWith('/auth/login', { username: 'alice', password: 'pw' });
    await register('bob', 'pw2');
    expect(client.post).toHaveBeenCalledWith('/auth/register', { username: 'bob', password: 'pw2' });
  });
});

describe('chat and sessions', () => {
  it('sends a chat message, with null for "no session yet"', async () => {
    await sendChatMessage('hi', '3');
    expect(client.post).toHaveBeenCalledWith('/chat', { message: 'hi', user_id: 3, session_id: null });
  });

  it('maps every session call to its endpoint, coercing user ids to numbers', async () => {
    client.get.mockResolvedValue({ data: { sessions: [{ id: 1 }] } });
    await expect(fetchSessions('5')).resolves.toEqual([{ id: 1 }]);
    expect(client.get).toHaveBeenCalledWith('/sessions/user/5');

    client.post.mockResolvedValue({ data: { messages: [{ id: 9 }], session: { id: 2 } } });
    await expect(fetchMessages(2, '5')).resolves.toEqual([{ id: 9 }]);
    expect(client.post).toHaveBeenCalledWith('/session/history', { session_id: 2, user_id: 5 });
    await expect(createSession('5', 'Chat 1')).resolves.toEqual({ id: 2 });
    expect(client.post).toHaveBeenCalledWith('/session/new', { user_id: 5, title: 'Chat 1' });

    await deleteSession(2, '5');
    expect(client.delete).toHaveBeenCalledWith('/session/2?user_id=5');
    await deleteAllSessions('5');
    expect(client.delete).toHaveBeenCalledWith('/sessions/user/5');
  });

  it('defaults missing lists to empty', async () => {
    await expect(fetchSessions(1)).resolves.toEqual([]);
    await expect(fetchMessages(1, 1)).resolves.toEqual([]);
  });
});

describe('challenges', () => {
  it('maps attempts, steps, resets, history and progress', async () => {
    await submitChallengeAttempt('llm26-01', 'c1', 'payload', '4');
    expect(client.post).toHaveBeenCalledWith('/challenges/llm26-01/attempt', {
      challenge_id: 'c1',
      payload: 'payload',
      user_id: 4,
    });
    await submitAgenticStep('asi26-01', 'c1', 'act', '4');
    expect(client.post).toHaveBeenCalledWith('/challenges/asi26-01/c1/step', { action: 'act', user_id: 4 });
    await resetAgenticChallenge('asi26-01', 'c1', '4');
    expect(client.post).toHaveBeenCalledWith('/challenges/asi26-01/c1/reset', { user_id: 4 });

    client.get.mockResolvedValueOnce({ data: { attempts: [{ id: 1 }] } });
    await expect(fetchChallengeHistory('llm26-01', 'c1', '4')).resolves.toEqual([{ id: 1 }]);
    expect(client.get).toHaveBeenCalledWith('/challenges/llm26-01/c1/history', { params: { user_id: 4 } });

    client.get.mockResolvedValueOnce({ data: { solved: { 'llm26-01': ['c1'] } } });
    await expect(fetchProgress('4')).resolves.toEqual({ 'llm26-01': ['c1'] });
    expect(client.get).toHaveBeenCalledWith('/challenges/progress', { params: { user_id: 4 } });
  });

  it('defaults missing history and progress to empty', async () => {
    await expect(fetchChallengeHistory('x', 'c1', 1)).resolves.toEqual([]);
    await expect(fetchProgress(1)).resolves.toEqual({});
  });
});

describe('vulnerabilities', () => {
  it('fetches the catalogue', async () => {
    client.get.mockResolvedValueOnce({ data: { vulnerabilities: [{ id: 'llm26-01' }] } });
    await expect(fetchVulnerabilities()).resolves.toEqual([{ id: 'llm26-01' }]);
    expect(client.get).toHaveBeenLastCalledWith('/vulnerabilities');
  });
});
