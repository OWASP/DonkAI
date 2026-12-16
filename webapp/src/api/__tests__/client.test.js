import client from '../client';

// Answer every request locally with the headers it was sent with.
const echoHeaders = async (config) => ({
  data: config.headers,
  status: 200,
  statusText: 'OK',
  headers: {},
  config,
});

describe('api client', () => {
  const realAdapter = client.defaults.adapter;

  beforeEach(() => {
    client.defaults.adapter = echoHeaders;
    localStorage.clear();
  });

  afterAll(() => {
    client.defaults.adapter = realAdapter;
  });

  it('targets the API base URL', () => {
    expect(client.defaults.baseURL).toBe('http://localhost:8000');
  });

  it('sends the stored token as a bearer header', async () => {
    localStorage.setItem('token', 'user_7_token');
    const { data } = await client.get('/anything');
    expect(data.Authorization).toBe('Bearer user_7_token');
  });

  it('sends no Authorization header when logged out', async () => {
    const { data } = await client.get('/anything');
    expect(data.Authorization).toBeUndefined();
  });
});
