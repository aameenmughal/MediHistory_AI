const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (data?.detail) detail = data.detail;
    } catch {
      // ignore parse error
    }
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  getPatients: () => request('/patients'),
  createPatient: (payload) =>
    request('/patients', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),
  deletePatient: (patientId) =>
    request(`/patients/${patientId}`, { method: 'DELETE' }),

  getDocuments: (patientId) =>
    request(patientId ? `/documents?patient_id=${patientId}` : '/documents'),
  getDocumentDetails: (documentId) =>
    request(`/documents/${documentId}/details`),
  uploadDocument: (formData) =>
    request('/documents/upload', { method: 'POST', body: formData }),
  reprocessDocument: (documentId) =>
    request(`/documents/${documentId}/reprocess`, { method: 'POST' }),
  deleteDocument: (documentId) =>
    request(`/documents/${documentId}`, { method: 'DELETE' }),
  getDocumentFileUrl: (documentId) => `${API_BASE}/documents/${documentId}/file`,

  getMedicalHistory: (patientId) =>
    request(`/patients/${patientId}/medical-history`),

  chatWithPatient: (patientId, question) =>
    request(`/patients/${patientId}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question }),
    }),
};
