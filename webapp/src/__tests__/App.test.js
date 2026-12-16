import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import App from '../App';
import { login, register } from '../api/auth';

jest.mock('../api/auth');
// The shell after login has its own tests; here it only has to show who is in.
jest.mock('../components/ChatInterface', () => ({ user, onLogout }) => (
  <div>
    <span>signed in as {user.username} #{user.id}</span>
    <button onClick={onLogout}>logout</button>
  </div>
));

async function fillAndSubmit(button = 'login') {
  await userEvent.type(screen.getByLabelText('username:'), 'alice');
  await userEvent.type(screen.getByLabelText('password:'), 'password123');
  await userEvent.click(screen.getByRole('button', { name: button }));
}

describe('App', () => {
  beforeEach(() => {
    localStorage.clear();
    delete document.documentElement.dataset.theme;
  });

  it('logs in, stores user and token, and shows the lab', async () => {
    login.mockResolvedValue({ user: { id: '1', username: 'alice' }, token: 'user_1_token' });
    render(<App />);
    await fillAndSubmit();

    expect(login).toHaveBeenCalledWith('alice', 'password123');
    expect(await screen.findByText('signed in as alice #1')).toBeInTheDocument();
    expect(JSON.parse(localStorage.getItem('user'))).toEqual({ id: 1, username: 'alice' });
    expect(localStorage.getItem('token')).toBe('user_1_token');
  });

  it('shows the API error on a failed login and stays on the form', async () => {
    login.mockRejectedValue({ response: { data: { detail: 'Invalid credentials' } } });
    render(<App />);
    await fillAndSubmit();

    expect(await screen.findByText('Invalid credentials')).toBeInTheDocument();
    expect(screen.getByLabelText('username:')).toBeEnabled();
    expect(localStorage.getItem('user')).toBeNull();
  });

  it('rejects a response without a usable user', async () => {
    login.mockResolvedValue({ user: { id: 'abc' } });
    render(<App />);
    await fillAndSubmit();
    expect(await screen.findByText('Login failed: invalid server response')).toBeInTheDocument();
  });

  it('registers through the toggle', async () => {
    register.mockResolvedValue({ user: { id: 9, username: 'alice' }, token: 'user_9_token' });
    render(<App />);
    await userEvent.click(screen.getByRole('button', { name: 'need an account? register' }));
    await fillAndSubmit('register');

    expect(register).toHaveBeenCalledWith('alice', 'password123');
    expect(login).not.toHaveBeenCalled();
    expect(await screen.findByText('signed in as alice #9')).toBeInTheDocument();
  });

  it('restores a stored session and logs out cleanly', async () => {
    localStorage.setItem('user', JSON.stringify({ id: 2, username: 'bob' }));
    localStorage.setItem('token', 'user_2_token');
    render(<App />);
    expect(await screen.findByText('signed in as bob #2')).toBeInTheDocument();

    await userEvent.click(screen.getByRole('button', { name: 'logout' }));
    expect(screen.getByLabelText('username:')).toBeInTheDocument();
    expect(localStorage.getItem('user')).toBeNull();
    expect(localStorage.getItem('token')).toBeNull();
  });

  it('drops a corrupt stored user', () => {
    localStorage.setItem('user', '{not json');
    render(<App />);
    expect(screen.getByLabelText('username:')).toBeInTheDocument();
    expect(localStorage.getItem('user')).toBeNull();
  });

  it('applies the saved theme, dark by default', () => {
    const { unmount } = render(<App />);
    expect(document.documentElement.dataset.theme).toBe('dark');
    unmount();
    localStorage.setItem('theme', 'light');
    render(<App />);
    expect(document.documentElement.dataset.theme).toBe('light');
  });
});
