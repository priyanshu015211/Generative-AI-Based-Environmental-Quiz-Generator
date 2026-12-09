const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  let payload = null;
  try { payload = await response.json(); } catch { payload = null; }
  if (!response.ok) {
    const detail = payload?.detail;
    const message = Array.isArray(detail)
      ? detail.map((item) => (typeof item === 'string' ? item : item?.msg || 'Invalid request')).join(' ')
      : detail;
    throw new Error(message || `Request failed (${response.status}).`);
  }
  return payload;
}

export const api = {
  health: () => request('/api/health'),
  curriculum: () => request('/api/curriculum'),
  educationOptions: () => request('/api/education/options'),
  evsOptions: (profile) => {
    if (!profile?.education_system) throw new Error('Create an academic profile to load EVS content.');
    const params = new URLSearchParams({ education_system: profile.education_system });
    if (profile.education_system === 'SCHOOL') {
      params.set('board_code', profile.board_code || '');
      params.set('grade_code', profile.grade_code || '');
      params.set('academic_session', profile.academic_session || '');
      params.set('medium_of_instruction', profile.medium_of_instruction || '');
    } else {
      params.set('semester', String(profile.semester || ''));
      params.set('scheme_code', profile.scheme_code || '2025');
      params.set('pathway_code', profile.pathway_code || '');
    }
    return request(`/api/evs/options?${params.toString()}`);
  },
  saveProfile: (profile) => request('/api/profile', { method: 'POST', body: JSON.stringify(profile) }),
  saveSchoolProfile: (profile) => request('/api/profile/school', { method: 'POST', body: JSON.stringify(profile) }),
  createEvsQuiz: (configuration) => request('/api/quiz/evs', { method: 'POST', body: JSON.stringify(configuration) }),
  analyticsSummary: (learnerId) => request(`/api/analytics/summary?learner_id=${encodeURIComponent(learnerId)}`),
  submitQuiz: (quizId, answers) => request(`/api/quiz/${quizId}/submit`, {
    method: 'POST', body: JSON.stringify({ answers }),
  }),
};
