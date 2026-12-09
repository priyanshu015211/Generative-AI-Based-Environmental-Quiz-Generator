const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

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
  courses: (semester, pathway) =>
    request(`/api/curriculum/semesters/${semester}/courses?pathway_code=${encodeURIComponent(pathway)}`),
  courseSyllabus: (semester, pathway, courseCode) =>
    request(`/api/curriculum/semesters/${semester}/courses/${encodeURIComponent(courseCode)}/syllabus?pathway_code=${encodeURIComponent(pathway)}`),
  saveProfile: (profile) =>
    request('/api/profile', { method: 'POST', body: JSON.stringify(profile) }),
  saveSchoolProfile: (profile) =>
    request('/api/profile/school', { method: 'POST', body: JSON.stringify(profile) }),
  schoolCurriculum: ({ boardCode, gradeCode, academicSession, medium }) => {
    const params = new URLSearchParams({
      board_code: boardCode,
      grade_code: gradeCode,
      academic_session: academicSession,
      medium_of_instruction: medium,
    });
    return request(`/api/school-curriculum?${params.toString()}`);
  },
  quizOptions: () => request('/api/quiz/options'),
  curriculumQuestionBankOptions: () => request('/api/question-bank/options'),
  createCurriculumQuiz: (configuration) =>
    request('/api/quiz/curriculum', { method: 'POST', body: JSON.stringify(configuration) }),
  createQuiz: (configuration) =>
    request('/api/quiz', { method: 'POST', body: JSON.stringify(configuration) }),
  analyticsSummary: (learnerId) =>
    request(`/api/analytics/summary?learner_id=${encodeURIComponent(learnerId)}`),
  submitQuiz: (quizId, answers) =>
    request(`/api/quiz/${quizId}/submit`, {
      method: 'POST',
      body: JSON.stringify({ answers }),
    }),
};
