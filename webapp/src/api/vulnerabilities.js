import client from './client';

/**
 * Fetches the full list of vulnerabilities (metadata + overview + challenges + prevention).
 * @returns {Promise<Array>} Array of vulnerability objects
 */
export async function fetchVulnerabilities() {
  const response = await client.get('/vulnerabilities');
  return response.data.vulnerabilities || [];
}
