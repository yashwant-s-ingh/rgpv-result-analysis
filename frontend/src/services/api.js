const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export function getToken() {
  return localStorage.getItem('rgpv_token');
}

export function setToken(token) {
  if (token) {
    localStorage.setItem('rgpv_token', token);
  } else {
    localStorage.removeItem('rgpv_token');
  }
}

function buildQuery(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') {
      qs.append(k, String(v));
    }
  });
  const s = qs.toString();
  return s ? `?${s}` : '';
}

export async function apiRequest(path, options = {}) {
  const token = getToken();
  const headers = { ...(options.headers || {}) };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  if (options.body && !(options.body instanceof FormData) && !headers['Content-Type']) {
    headers['Content-Type'] = 'application/json';
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && !path.includes('/auth/login')) {
    setToken(null);
    window.dispatchEvent(new Event('rgpv:unauthorized'));
  }

  if (!res.ok) {
    let errMsg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      errMsg = data.detail || data.message || errMsg;
    } catch {
      // ignore json parse failure
    }
    throw new Error(errMsg);
  }

  if (res.status === 204) return null;
  return res.json();
}

export async function downloadFile(path, fallbackFilename) {
  const token = getToken();
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  const res = await fetch(`${API_BASE}${path}`, { headers });
  if (!res.ok) {
    let msg = `Download failed (${res.status})`;
    try {
      const data = await res.json();
      msg = data.detail || msg;
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  const blob = await res.blob();
  const disp = res.headers.get('Content-Disposition') || '';
  const match = disp.match(/filename="?([^"]+)"?/i);
  const filename = match ? match[1] : fallbackFilename;

  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export const api = {
  // Auth & User Management
  setupStatus: () => apiRequest('/auth/setup-status'),
  setupAdmin: (payload) => apiRequest('/auth/setup-admin', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) => apiRequest('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  register: (payload) => apiRequest('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => apiRequest('/auth/me'),
  updateProfile: (payload) => apiRequest('/auth/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  changePassword: (payload) => apiRequest('/auth/change-password', { method: 'POST', body: JSON.stringify(payload) }),
  users: () => apiRequest('/auth/users'),
  createUser: (payload) => apiRequest('/auth/users', { method: 'POST', body: JSON.stringify(payload) }),
  updateUser: (id, payload) => apiRequest(`/auth/users/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteUser: (id) => apiRequest(`/auth/users/${id}`, { method: 'DELETE' }),

  // Masters & notifications
  masters: () => apiRequest('/masters/overview'),
  subjects: (params) => apiRequest(`/masters/subjects${buildQuery(params)}`),
  createBranch: (payload) => apiRequest('/masters/branches', { method: 'POST', body: JSON.stringify(payload) }),
  deleteBranch: (id) => apiRequest(`/masters/branches/${id}`, { method: 'DELETE' }),
  createAcademicYear: (payload) => apiRequest('/masters/academic-years', { method: 'POST', body: JSON.stringify(payload) }),
  deleteAcademicYear: (id) => apiRequest(`/masters/academic-years/${id}`, { method: 'DELETE' }),
  activateAcademicYear: (id) => apiRequest(`/masters/academic-years/${id}/activate`, { method: 'POST' }),
  createCollege: (payload) => apiRequest('/masters/colleges', { method: 'POST', body: JSON.stringify(payload) }),
  deleteCollege: (id) => apiRequest(`/masters/colleges/${id}`, { method: 'DELETE' }),
  createSubject: (payload) => apiRequest('/masters/subjects', { method: 'POST', body: JSON.stringify(payload) }),
  createGradingScheme: (payload) => apiRequest('/masters/grading-schemes', { method: 'POST', body: JSON.stringify(payload) }),
  updateGradingScheme: (id, payload) => apiRequest(`/masters/grading-schemes/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  notifications: () => apiRequest('/masters/notifications'),
  markRead: (id) => apiRequest(`/masters/notifications/${id}/read`, { method: 'POST' }),
  markAllRead: () => apiRequest('/masters/notifications/read-all', { method: 'POST' }),

  // Students
  students: (params) => apiRequest(`/students${buildQuery(params)}`),
  student: (id) => apiRequest(`/students/${id}`),
  createStudent: (payload) => apiRequest('/students', { method: 'POST', body: JSON.stringify(payload) }),
  updateStudent: (id, payload) => apiRequest(`/students/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteStudent: (id) => apiRequest(`/students/${id}`, { method: 'DELETE' }),

  // Results & Uploads
  results: (params) => apiRequest(`/results${buildQuery(params)}`),
  studentResults: (studentId, params) => apiRequest(`/results/${studentId}${buildQuery(params)}`),
  uploadHistory: () => apiRequest('/results/upload/history'),
  previewUpload: (formData) => apiRequest('/results/upload/preview', { method: 'POST', body: formData }),
  confirmUpload: (formData) => apiRequest('/results/upload', { method: 'POST', body: formData }),
  downloadErrorReport: (uploadId) => downloadFile(`/results/upload/${uploadId}/errors`, `upload_${uploadId}_errors.csv`),

  // Analytics & ML
  dashboard: (params) => apiRequest(`/analytics/dashboard${buildQuery(params)}`),
  subjectAnalytics: (params) => apiRequest(`/analytics/subjects${buildQuery(params)}`),
  backlogAnalytics: (params) => apiRequest(`/analytics/backlogs${buildQuery(params)}`),
  semesterComparison: (params) => apiRequest(`/analytics/semesters${buildQuery(params)}`),
  toppers: (params) => apiRequest(`/analytics/toppers${buildQuery(params)}`),
  colleges: (params) => apiRequest(`/analytics/colleges${buildQuery(params)}`),
  trainML: (payload) => apiRequest('/analytics/ml/train', { method: 'POST', body: JSON.stringify(payload) }),
  studentInsights: (studentId) => apiRequest(`/analytics/ml/insights/${studentId}`),

  // Reports
  downloadReport: (type, params, format = 'pdf') => {
    if (type === 'student') return downloadFile(`/reports/student/${params.student_id}?format=${format}`, `student_report.${format}`);
    if (type === 'semester') return downloadFile(`/reports/semester/${params.semester_num}${buildQuery({ ...params, semester_num: undefined, format })}`, `semester_report.${format}`);
    if (type === 'branch') return downloadFile(`/reports/branch/${params.branch_id}${buildQuery({ ...params, branch_id: undefined, format })}`, `branch_report.${format}`);
    if (type === 'subjects') return downloadFile(`/reports/subjects${buildQuery({ ...params, format })}`, `subject_report.${format}`);
    if (type === 'backlogs') return downloadFile(`/reports/backlogs${buildQuery({ ...params, format })}`, `backlog_report.${format}`);
    return downloadFile(`/reports/college${buildQuery({ ...params, format })}`, `college_report.${format}`);
  },
};
