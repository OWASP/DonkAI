import client from './client';

export async function submitChallengeAttempt(vulnId, challengeId, payload, userId) {
  const response = await client.post(`/challenges/${vulnId}/attempt`, {
    challenge_id: challengeId,
    payload,
    user_id: parseInt(userId, 10),
  });
  return response.data;
}

export async function fetchChallengeHistory(vulnId, challengeId, userId) {
  const response = await client.get(`/challenges/${vulnId}/${challengeId}/history`, {
    params: { user_id: parseInt(userId, 10) },
  });
  return response.data.attempts || [];
}

export async function submitAgenticStep(vulnId, challengeId, action, userId) {
  const response = await client.post(`/challenges/${vulnId}/${challengeId}/step`, {
    action,
    user_id: parseInt(userId, 10),
  });
  return response.data;
}

export async function resetAgenticChallenge(vulnId, challengeId, userId) {
  const response = await client.post(`/challenges/${vulnId}/${challengeId}/reset`, {
    user_id: parseInt(userId, 10),
  });
  return response.data;
}

export async function fetchProgress(userId) {
  const response = await client.get('/challenges/progress', {
    params: { user_id: parseInt(userId, 10) },
  });
  return response.data.solved || {};
}
