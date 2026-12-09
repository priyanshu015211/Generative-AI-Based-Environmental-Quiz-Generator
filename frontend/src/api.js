const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    credentials: 'include',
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

export function buildEvsProfileContext(profile, topicId) {
  if (!profile?.education_system || !topicId) throw new Error('Select an academic profile and EVS topic.');
  // Learner identity is carried by an HttpOnly signed cookie, never by request JSON.
  const payload = { education_system: profile.education_system, topic_id: topicId };
  if (profile.education_system === 'SCHOOL') {
    payload.board_code = profile.board_code;
    payload.grade_code = profile.grade_code;
    payload.academic_session = profile.academic_session;
    payload.medium_of_instruction = profile.medium_of_instruction;
  } else {
    payload.semester = profile.semester;
    payload.scheme_code = profile.scheme_code || '2025';
    payload.pathway_code = profile.pathway_code;
  }
  return payload;
}

export const api = {
  health: () => request('/api/health'),
  authMe: () => request('/api/auth/me'),
  authRegister: (payload) => request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  authVerifyEmail: (payload) => request('/api/auth/verify-email', { method: 'POST', body: JSON.stringify(payload) }),
  authResendVerification: (payload) => request('/api/auth/verify-email/resend', { method: 'POST', body: JSON.stringify(payload) }),
  authRequestPasswordReset: (payload) => request('/api/auth/password-reset/request', { method: 'POST', body: JSON.stringify(payload) }),
  authConfirmPasswordReset: (payload) => request('/api/auth/password-reset/confirm', { method: 'POST', body: JSON.stringify(payload) }),
  authLogin: (payload) => request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  authLogout: () => request('/api/auth/logout', { method: 'POST', body: JSON.stringify({}) }),
  parentChildren: () => request('/api/parent/children'),
  createManagedChild: (payload) => request('/api/parent/children', { method: 'POST', body: JSON.stringify(payload) }),
  selectManagedChild: (childId) => request(`/api/parent/children/${encodeURIComponent(childId)}/select`, { method: 'POST', body: JSON.stringify({}) }),
  deleteManagedChild: (childId) => request(`/api/parent/children/${encodeURIComponent(childId)}`, { method: 'DELETE' }),
  listEducatorAccess: (childId) => request(`/api/parent/children/${encodeURIComponent(childId)}/educator-access`),
  grantEducatorAccess: (childId, payload) => request(`/api/parent/children/${encodeURIComponent(childId)}/educator-access`, { method: 'POST', body: JSON.stringify(payload) }),
  revokeEducatorAccess: (childId, accessId) => request(`/api/parent/children/${encodeURIComponent(childId)}/educator-access/${encodeURIComponent(accessId)}`, { method: 'DELETE' }),
  createClassroom: (payload) => request('/api/educator/classrooms', { method: 'POST', body: JSON.stringify(payload) }),
  educatorClassrooms: () => request('/api/educator/classrooms'),
  educatorStudents: (classroomId) => request(`/api/educator/classrooms/${encodeURIComponent(classroomId)}/students`),
  educatorStudentProgress: (studentId) => request(`/api/educator/students/${encodeURIComponent(studentId)}/progress`),
  educatorReviewQueue: () => request('/api/educator/question-drafts/review-queue'),
  educatorReviewQuestion: (draftId, questionId, payload) => request(`/api/educator/question-drafts/${encodeURIComponent(draftId)}/${encodeURIComponent(questionId)}/review`, { method: 'POST', body: JSON.stringify(payload) }),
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
  analyticsSummary: () => request('/api/analytics/summary'),
  submitQuiz: (quizId, answers) => request(`/api/quiz/${quizId}/submit`, { method: 'POST', body: JSON.stringify({ answers }) }),
  aiStatus: () => request('/api/ai/status'),
  generateEvsQuestions: (configuration) => request('/api/ai/questions/generate', { method: 'POST', body: JSON.stringify(configuration) }),
  listQuestionDrafts: () => request('/api/ai/question-drafts'),
  tutorChat: (configuration) => request('/api/ai/tutor/chat', { method: 'POST', body: JSON.stringify(configuration) }),
  videoRecommendations: (configuration) => request('/api/videos/recommendations', { method: 'POST', body: JSON.stringify(configuration) }),
  learningPlan: (learnerStage) => {
    const params = new URLSearchParams();
    if (learnerStage) params.set('learner_stage', learnerStage);
    return request(`/api/learning/plan?${params.toString()}`);
  },
};
