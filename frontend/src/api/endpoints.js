import client from "./client";

// --- Auth ------------------------------------------------------------
export const authApi = {
  register: (data) => client.post("/api/auth/register", data),
  login: (data) => client.post("/api/auth/login", data),
  me: () => client.get("/api/auth/me"),
};

// --- Students / profile ------------------------------------------------
export const studentsApi = {
  myProfile: () => client.get("/api/students/me"),
  updateMyProfile: (data) => client.put("/api/students/me", data),
  list: (params) => client.get("/api/students", { params }),
  get: (id) => client.get(`/api/students/${id}`),
};

// --- Subjects / enrollment ------------------------------------------------
export const subjectsApi = {
  list: (params) => client.get("/api/subjects", { params }),
  create: (data) => client.post("/api/subjects", data),
  mine: () => client.get("/api/subjects/mine"),
  enroll: (data) => client.post("/api/subjects/enroll", data),
  studentsIn: (subjectId) => client.get(`/api/subjects/${subjectId}/students`),
};

// --- Notices ------------------------------------------------
export const noticesApi = {
  list: () => client.get("/api/notices"),
  create: (data) => client.post("/api/notices", data),
  deactivate: (id) => client.delete(`/api/notices/${id}`),
};

// --- Attendance ------------------------------------------------
export const attendanceApi = {
  me: () => client.get("/api/attendance/me"),
  ofStudent: (studentId) => client.get(`/api/attendance/student/${studentId}`),
  mark: (data) => client.post("/api/attendance/mark", data),
  markBulk: (data) => client.post("/api/attendance/mark-bulk", data),
  records: (subjectId, onDate) =>
    client.get(`/api/attendance/records/${subjectId}`, { params: onDate ? { on_date: onDate } : {} }),
};

// --- Academics: marks + assignments ------------------------------------------------
export const academicsApi = {
  recordMark: (data) => client.post("/api/academics/marks", data),
  myMarks: () => client.get("/api/academics/marks/me"),
  studentMarks: (studentId) => client.get(`/api/academics/marks/student/${studentId}`),
  createAssignment: (data) => client.post("/api/academics/assignments", data),
  listAssignments: (subjectId) => client.get("/api/academics/assignments", { params: subjectId ? { subject_id: subjectId } : {} }),
  submitAssignment: (data) => client.post("/api/academics/assignments/submit", data),
  facultyMarkSubmission: (studentId, data) =>
    client.post("/api/academics/assignments/mark-submission", data, { params: { student_id: studentId } }),
};

// --- Disputes ------------------------------------------------
export const disputesApi = {
  create: (data) => client.post("/api/disputes", data),
  mine: () => client.get("/api/disputes/me"),
  queue: (status = "pending") => client.get("/api/disputes/queue", { params: { status_filter: status } }),
  review: (id, data) => client.patch(`/api/disputes/${id}`, data),
};

// --- Risk ------------------------------------------------
export const riskApi = {
  me: () => client.get("/api/risk/me"),
  recompute: () => client.post("/api/risk/recompute"),
  ofStudent: (studentId) => client.get(`/api/risk/student/${studentId}`),
  atRiskStudents: () => client.get("/api/risk/at-risk-students"),
};

// --- AI Coach ------------------------------------------------
export const coachApi = {
  weekly: () => client.get("/api/coach/weekly"),
  generate: (data = {}) => client.post("/api/coach/generate", data),
  toggleComplete: (itemId) => client.patch(`/api/coach/items/${itemId}/complete`),
};

// --- Career roadmap / Career Intelligence module --------------------
export const careerApi = {
  tracks: () => client.get("/api/career/tracks"),
  createTrack: (name, description) => client.post("/api/career/tracks", null, { params: { name, description } }),
  createMilestone: (params) => client.post("/api/career/milestones", null, { params }),
  selectGoal: (trackId) => client.post("/api/career/goal", { track_id: trackId }),
  myRoadmap: () => client.get("/api/career/roadmap/me"),
  skillGraph: (trackId) => client.get(`/api/career/tracks/${trackId}/skill-graph`),
  skillGap: (trackId) => client.get(`/api/career/tracks/${trackId}/skill-gap`),
  nextBestAction: () => client.get("/api/career/next-best-action"),
  readiness: () => client.get("/api/career/readiness"),
  weeklyMission: () => client.get("/api/career/weekly-mission"),
  logPractice: (nodeId) => client.post(`/api/career/skill-nodes/${nodeId}/practice`),
};

// --- Resume Builder ------------------------------------------------
export const resumeApi = {
  me: () => client.get("/api/resume/me"),
  update: (data) => client.put("/api/resume/me", data),
  score: () => client.get("/api/resume/score"),
  improveText: (text, sectionType = "bullet") => client.post("/api/resume/improve-text", { text, section_type: sectionType }),
  addEducation: (data) => client.post("/api/resume/education", data),
  updateEducation: (id, data) => client.put(`/api/resume/education/${id}`, data),
  deleteEducation: (id) => client.delete(`/api/resume/education/${id}`),
  addExperience: (data) => client.post("/api/resume/experience", data),
  updateExperience: (id, data) => client.put(`/api/resume/experience/${id}`, data),
  deleteExperience: (id) => client.delete(`/api/resume/experience/${id}`),
  addProject: (data) => client.post("/api/resume/projects", data),
  updateProject: (id, data) => client.put(`/api/resume/projects/${id}`, data),
  deleteProject: (id) => client.delete(`/api/resume/projects/${id}`),
  addCertification: (data) => client.post("/api/resume/certifications", data),
  updateCertification: (id, data) => client.put(`/api/resume/certifications/${id}`, data),
  deleteCertification: (id) => client.delete(`/api/resume/certifications/${id}`),
  jdMatch: (jobDescription) => client.post("/api/resume/jd-match", { job_description: jobDescription }),
};

// --- Mock Interview ------------------------------------------------
export const interviewApi = {
  start: (trackId) => client.post("/api/interview/start", trackId ? { track_id: trackId } : {}),
  resume: (attemptId) => client.get(`/api/interview/${attemptId}`),
  answer: (attemptId, data) => client.post(`/api/interview/${attemptId}/answer`, data),
  finish: (attemptId) => client.post(`/api/interview/${attemptId}/finish`),
  readiness: () => client.get("/api/interview/readiness"),
  history: () => client.get("/api/interview/history/me"),
};

// --- Skill Passport ------------------------------------------------
export const skillPassportApi = {
  get: () => client.get("/api/skill-passport/"),
  recalculate: () => client.post("/api/skill-passport/recalculate"),
  gaps: () => client.get("/api/skill-passport/gaps"),
  timeline: (limit) => client.get("/api/skill-passport/timeline", { params: limit ? { limit } : {} }),
  skillDetail: (nodeId) => client.get(`/api/skill-passport/skills/${nodeId}`),
  skillEvidence: (nodeId) => client.get(`/api/skill-passport/skills/${nodeId}/evidence`),
};

// --- GitHub / Project Analyzer ------------------------------------------------
export const githubApi = {
  analyze: (repoUrl) => client.post("/api/github/analyze", { repo_url: repoUrl }),
};

// --- 15-Minute Skill Challenge ------------------------------------------------
export const challengesApi = {
  start: (data) => client.post("/api/challenges/start", data),
  resume: (attemptId) => client.get(`/api/challenges/${attemptId}`),
  answer: (attemptId, data) => client.post(`/api/challenges/${attemptId}/answer`, data),
  finish: (attemptId) => client.post(`/api/challenges/${attemptId}/finish`),
  history: () => client.get("/api/challenges/history/me"),
};

// --- Opportunities ------------------------------------------------
export const opportunitiesApi = {
  create: (data) => client.post("/api/opportunities", data),
  listAll: () => client.get("/api/opportunities"),
  matched: () => client.get("/api/opportunities/matched"),
};

// --- Feedback ------------------------------------------------
export const feedbackApi = {
  submit: (data) => client.post("/api/feedback", data),
  mine: () => client.get("/api/feedback/me"),
  all: () => client.get("/api/feedback/all"),
  updateStatus: (id, status) => client.patch(`/api/feedback/${id}/status`, { status }),
  campusHealth: () => client.get("/api/feedback/campus-health"),
};

// --- Admin ------------------------------------------------
export const adminApi = {
  overview: () => client.get("/api/admin/overview"),
  users: () => client.get("/api/admin/users"),
  deactivateUser: (id) => client.patch(`/api/admin/users/${id}/deactivate`),
};
