import React from 'react';
import { renderHook, waitFor } from '@testing-library/react';

// The hook caches the catalogue at module level: load a fresh copy per test.
// The isolated registry must still share this React instance with renderHook.
function loadHook(fetchImpl) {
  let hook;
  let api;
  jest.isolateModules(() => {
    jest.doMock('react', () => React);
    jest.doMock('../../api/vulnerabilities', () => ({ fetchVulnerabilities: jest.fn(fetchImpl) }));
    api = require('../../api/vulnerabilities');
    hook = require('../useVulnerabilities').useVulnerabilities;
  });
  return { useVulnerabilities: hook, api };
}

describe('useVulnerabilities', () => {
  it('loads the catalogue', async () => {
    const { useVulnerabilities } = loadHook(() => Promise.resolve([{ id: 'llm26-01' }]));
    const { result } = renderHook(() => useVulnerabilities());
    expect(result.current.loading).toBe(true);
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.vulnerabilities).toEqual([{ id: 'llm26-01' }]);
    expect(result.current.error).toBeNull();
  });

  it('serves later mounts from the cache without refetching', async () => {
    const { useVulnerabilities, api } = loadHook(() => Promise.resolve([{ id: 'llm26-01' }]));
    const { result: firstMount } = renderHook(() => useVulnerabilities());
    await waitFor(() => expect(firstMount.current.loading).toBe(false));

    const { result: secondMount } = renderHook(() => useVulnerabilities());
    expect(secondMount.current.loading).toBe(false);
    expect(secondMount.current.vulnerabilities).toEqual([{ id: 'llm26-01' }]);
    expect(api.fetchVulnerabilities).toHaveBeenCalledTimes(1);
  });

  it('reports a failed load', async () => {
    const { useVulnerabilities } = loadHook(() => Promise.reject(new Error('Network Error')));
    const { result } = renderHook(() => useVulnerabilities());
    await waitFor(() => expect(result.current.loading).toBe(false));
    expect(result.current.error).toBe('Network Error');
    expect(result.current.vulnerabilities).toEqual([]);
  });
});
