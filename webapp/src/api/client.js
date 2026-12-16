import axios from 'axios';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const client = axios.create({
  baseURL: API_URL,
});

// Replays the login/register token on every request. The backend token
// itself stays intentionally simple (no expiry/signature) - this only
// makes the plumbing real enough for challenges that target a leaked or
// misused bearer token.
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export default client;
