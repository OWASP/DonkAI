import React, { useState, useEffect } from 'react';
import ChatInterface from './components/ChatInterface';
import './styles/App.css';
import { login, register } from './api/auth';
import { parseApiError, normalizeUser } from './utils/helpers';

function App() {
  const [user, setUser] = useState(null);
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [isRegister, setIsRegister] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = localStorage.getItem('theme') || 'dark';
  }, []);

  useEffect(() => {
    try {
      const storedUser = localStorage.getItem('user');
      if (storedUser) {
        const parsed = normalizeUser(JSON.parse(storedUser));
        if (parsed && !isNaN(parsed.id)) {
          setUser(parsed);
        } else {
          localStorage.removeItem('user');
        }
      }
    } catch {
      localStorage.removeItem('user');
    }
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const authResult = isRegister
        ? await register(username, password)
        : await login(username, password);

      const userData = normalizeUser(authResult?.user);
      if (!userData || isNaN(userData.id)) {
        setError(`${isRegister ? 'Registration' : 'Login'} failed: invalid server response`);
        return;
      }

      setUser(userData);
      localStorage.setItem('user', JSON.stringify(userData));
      if (authResult?.token) {
        localStorage.setItem('token', authResult.token);
      }
      setUsername('');
      setPassword('');
      if (isRegister) setIsRegister(false);
    } catch (err) {
      setError(parseApiError(err));
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('user');
    localStorage.removeItem('token');
  };

  if (user) {
    return <ChatInterface user={user} onLogout={handleLogout} />;
  }

  return (
    <div className="App">
      <div className="auth-container">
        <div className="auth-card pane">
          <h2 className="pane-title">{isRegister ? 'register' : 'login'}</h2>
          <div className="auth-header">
            <h1>donkai</h1>
            <p className="auth-subtitle"># owasp top 10 for llms - 2025 &amp; 2026</p>
          </div>

          <form onSubmit={handleSubmit} className="auth-form">
            <div className="form-group">
              <label htmlFor="username">username:</label>
              <input
                id="username"
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="alice"
                required
                disabled={loading}
              />
            </div>

            <div className="form-group">
              <label htmlFor="password">password:</label>
              <input
                id="password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                required
                disabled={loading}
              />
            </div>

            {error && <div className="error-message">{error}</div>}

            <button type="submit" className="auth-button" disabled={loading}>
              {loading ? 'please wait…' : isRegister ? 'register' : 'login'}
            </button>

            <button
              type="button"
              onClick={() => {
                setIsRegister(!isRegister);
                setError('');
              }}
              className="toggle-auth-button"
              disabled={loading}
            >
              {isRegister ? 'have an account? login' : 'need an account? register'}
            </button>
          </form>

          <div className="auth-footer">
            <p className="warning-text">
              <strong>warning:</strong> educational environment. this system contains
              intentional vulnerabilities for learning purposes.
            </p>
            <p className="demo-credentials">
              demo account: <code>alice</code> / <code>password123</code>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
