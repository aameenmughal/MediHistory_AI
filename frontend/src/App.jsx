import React, { useEffect, useState } from 'react';
import {
  Users,
  FileText,
  Activity,
  MessageSquare,
  Plus,
  RefreshCw,
  Trash2,
  Eye,
  Upload,
} from 'lucide-react';
import { api } from './api';
import MedicalHistoryView from './components/MedicalHistoryView';
import DocumentViewer from './components/DocumentViewer';
import DocumentDetails from './components/DocumentDetails';
import ChatbotView from './components/ChatbotView';

export default function App() {
  const [view, setView] = useState('patients'); // patients | documents | details | history | viewer | chat
  const [patients, setPatients] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [error, setError] = useState('');

  // Add patient form
  const [showNewPatient, setShowNewPatient] = useState(false);
  const [newPatient, setNewPatient] = useState({
    full_name: '',
    date_of_birth: '',
    gender: 'Male',
    phone_number: '',
    blood_group: '',
  });

  // Upload document form
  const [showUpload, setShowUpload] = useState(false);
  const [uploadState, setUploadState] = useState({
    patient_id: '',
    document_type: 'Prescription',
    file: null,
  });
  const [uploading, setUploading] = useState(false);

  // Medical history state
  const [historyData, setHistoryData] = useState(null);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');

  // Document viewer state
  const [viewerDoc, setViewerDoc] = useState(null); // { id, title, returnTo }
  const [documentDetails, setDocumentDetails] = useState(null);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [detailsError, setDetailsError] = useState('');
  const [detailsReturnTo, setDetailsReturnTo] = useState('documents');

  // Multi-window chatbot state
  const [chatWindows, setChatWindows] = useState([
    { id: 'chat-1', title: 'Chat 1', patientId: '', messages: [] },
  ]);
  const [activeChatId, setActiveChatId] = useState('chat-1');

  const loadData = async () => {
    try {
      setError('');
      const [pts, docs] = await Promise.all([
        api.getPatients(),
        api.getDocuments(),
      ]);
      setPatients(pts);
      setDocuments(docs);
      if (pts.length > 0) {
        setChatWindows((prev) =>
          prev.map((w) => (w.patientId ? w : { ...w, patientId: pts[0].id }))
        );
      }
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleCreatePatient = async (e) => {
    e.preventDefault();
    try {
      setError('');
      await api.createPatient({
        ...newPatient,
        blood_group: newPatient.blood_group || null,
      });
      setNewPatient({
        full_name: '',
        date_of_birth: '',
        gender: 'Male',
        phone_number: '',
        blood_group: '',
      });
      setShowNewPatient(false);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeletePatient = async (patientId) => {
    try {
      setError('');
      await api.deletePatient(patientId);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUploadDocument = async (e) => {
    e.preventDefault();
    if (!uploadState.file || !uploadState.patient_id) return;
    setUploading(true);
    try {
      setError('');
      const fd = new FormData();
      fd.append('patient_id', uploadState.patient_id);
      fd.append('document_type', uploadState.document_type);
      fd.append('file', uploadState.file);
      await api.uploadDocument(fd);
      setShowUpload(false);
      setUploadState({ patient_id: '', document_type: 'Prescription', file: null });
      await loadData();
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleReprocess = async (docId) => {
    try {
      setError('');
      await api.reprocessDocument(docId);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteDocument = async (docId) => {
    try {
      setError('');
      await api.deleteDocument(docId);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleGenerateHistory = async (patientId) => {
    setView('history');
    setHistoryLoading(true);
    setHistoryError('');
    try {
      const data = await api.getMedicalHistory(patientId);
      setHistoryData(data);
    } catch (err) {
      setHistoryError(err.message);
      setHistoryData(null);
    } finally {
      setHistoryLoading(false);
    }
  };

  const openDocumentViewer = (docId, title, returnTo = 'history') => {
    setViewerDoc({ id: docId, title, returnTo });
    setView('viewer');
  };

  const openDocumentDetails = async (docId, returnTo = 'documents') => {
    setView('details');
    setDetailsReturnTo(returnTo);
    setDocumentDetails(null);
    setDetailsError('');
    setDetailsLoading(true);
    try {
      setDocumentDetails(await api.getDocumentDetails(docId));
    } catch (err) {
      setDetailsError(err.message);
    } finally {
      setDetailsLoading(false);
    }
  };

  const openChatForPatient = (patientId) => {
    const existing = chatWindows.find((w) => Number(w.patientId) === patientId);
    if (existing) {
      setActiveChatId(existing.id);
    } else {
      const id = `chat-${Date.now()}`;
      setChatWindows((prev) => [
        ...prev,
        { id, title: `Patient #${patientId}`, patientId, messages: [] },
      ]);
      setActiveChatId(id);
    }
    setView('chat');
  };

  const handleNewChatWindow = (patientId) => {
    const id = `chat-${Date.now()}`;
    setChatWindows((prev) => [
      ...prev,
      { id, title: `Chat ${prev.length + 1}`, patientId, messages: [] },
    ]);
    setActiveChatId(id);
  };

  const handleCloseChatWindow = (id) => {
    setChatWindows((prev) => {
      const next = prev.filter((w) => w.id !== id);
      if (activeChatId === id && next.length > 0) {
        setActiveChatId(next[0].id);
      }
      return next;
    });
  };

  const handleUpdateChatWindow = (id, updater) => {
    setChatWindows((prev) =>
      prev.map((w) => {
        if (w.id !== id) return w;
        const patch = typeof updater === 'function' ? updater(w) : updater;
        return { ...w, ...patch };
      })
    );
  };

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-title">MediHistory AI</div>
          <div className="brand-sub">Clinical Workspace</div>
        </div>
        <nav className="nav">
          <button
            className={`nav-btn ${view === 'patients' ? 'active' : ''}`}
            onClick={() => setView('patients')}
          >
            <Users size={16} /> Patients
          </button>
          <button
            className={`nav-btn ${view === 'documents' ? 'active' : ''}`}
            onClick={() => setView('documents')}
          >
            <FileText size={16} /> Documents
          </button>
          <button
            className={`nav-btn ${view === 'history' || view === 'viewer' ? 'active' : ''}`}
            onClick={() => setView('history')}
          >
            <Activity size={16} /> Medical History
          </button>
          <button
            className={`nav-btn ${view === 'chat' ? 'active' : ''}`}
            onClick={() => setView('chat')}
          >
            <MessageSquare size={16} /> AI Chat
          </button>
        </nav>
      </aside>

      <main className="main">
        {error && <div className="error-banner">{error}</div>}

        {view === 'patients' && (
          <div>
            <div className="page-header">
              <div>
                <h1 className="page-title">Patient Database</h1>
                <p className="page-subtitle">
                  {patients.length} registered patient{patients.length === 1 ? '' : 's'}
                </p>
              </div>
              <button
                className="btn btn-primary"
                onClick={() => setShowNewPatient((s) => !s)}
              >
                <Plus size={14} /> New Patient
              </button>
            </div>

            {showNewPatient && (
              <form className="card" style={{ marginBottom: 18 }} onSubmit={handleCreatePatient}>
                <div className="form-grid">
                  <div className="field">
                    <label>Full Name</label>
                    <input
                      required
                      value={newPatient.full_name}
                      onChange={(e) =>
                        setNewPatient({ ...newPatient, full_name: e.target.value })
                      }
                    />
                  </div>
                  <div className="field">
                    <label>Date of Birth</label>
                    <input
                      type="date"
                      required
                      value={newPatient.date_of_birth}
                      onChange={(e) =>
                        setNewPatient({ ...newPatient, date_of_birth: e.target.value })
                      }
                    />
                  </div>
                  <div className="field">
                    <label>Gender</label>
                    <select
                      value={newPatient.gender}
                      onChange={(e) =>
                        setNewPatient({ ...newPatient, gender: e.target.value })
                      }
                    >
                      <option>Male</option>
                      <option>Female</option>
                      <option>Other</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Phone Number</label>
                    <input
                      required
                      value={newPatient.phone_number}
                      onChange={(e) =>
                        setNewPatient({ ...newPatient, phone_number: e.target.value })
                      }
                    />
                  </div>
                  <div className="field">
                    <label>Blood Group</label>
                    <input
                      placeholder="e.g. O+"
                      value={newPatient.blood_group}
                      onChange={(e) =>
                        setNewPatient({ ...newPatient, blood_group: e.target.value })
                      }
                    />
                  </div>
                </div>
                <div style={{ padding: '0 16px 14px', display: 'flex', gap: 8 }}>
                  <button type="submit" className="btn btn-primary btn-sm">
                    Save Patient
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => setShowNewPatient(false)}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}

            <div className="card table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Full Name</th>
                    <th>DOB</th>
                    <th>Gender</th>
                    <th>Phone</th>
                    <th>Blood Group</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {patients.length === 0 ? (
                    <tr>
                      <td colSpan="7" style={{ color: 'var(--ink-subtle)' }}>
                        No patients found.
                      </td>
                    </tr>
                  ) : (
                    patients.map((p) => (
                      <tr key={p.id}>
                        <td className="mono">#{p.id}</td>
                        <td style={{ fontWeight: 600 }}>{p.full_name}</td>
                        <td className="mono">{p.date_of_birth}</td>
                        <td>{p.gender}</td>
                        <td className="mono">{p.phone_number}</td>
                        <td>{p.blood_group || '—'}</td>
                        <td>
                          <div className="actions-row">
                            <button
                              className="btn btn-primary btn-sm"
                              onClick={() => handleGenerateHistory(p.id)}
                            >
                              Generate History
                            </button>
                            <button
                              className="btn btn-sm"
                              onClick={() => openChatForPatient(p.id)}
                            >
                              Chat
                            </button>
                            <button
                              className="btn btn-danger btn-sm"
                              onClick={() => handleDeletePatient(p.id)}
                              title="Delete Patient & All Records"
                            >
                              <Trash2 size={13} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {view === 'documents' && (
          <div>
            <div className="page-header">
              <div>
                <h1 className="page-title">Document Database</h1>
                <p className="page-subtitle">
                  {documents.length} uploaded medical document{documents.length === 1 ? '' : 's'}
                </p>
              </div>
              <button
                className="btn btn-primary"
                onClick={() => setShowUpload((s) => !s)}
              >
                <Upload size={14} /> Upload Document
              </button>
            </div>

            {showUpload && (
              <form className="card" style={{ marginBottom: 18 }} onSubmit={handleUploadDocument}>
                <div className="form-grid">
                  <div className="field">
                    <label>Patient</label>
                    <select
                      required
                      value={uploadState.patient_id}
                      onChange={(e) =>
                        setUploadState({ ...uploadState, patient_id: e.target.value })
                      }
                    >
                      <option value="">Select patient...</option>
                      {patients.map((p) => (
                        <option key={p.id} value={p.id}>
                          #{p.id} — {p.full_name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label>Document Type</label>
                    <input
                      required
                      value={uploadState.document_type}
                      onChange={(e) =>
                        setUploadState({ ...uploadState, document_type: e.target.value })
                      }
                    />
                  </div>
                  <div className="field">
                    <label>File (Image / PDF)</label>
                    <input
                      type="file"
                      required
                      onChange={(e) =>
                        setUploadState({ ...uploadState, file: e.target.files?.[0] || null })
                      }
                    />
                  </div>
                </div>
                <div style={{ padding: '0 16px 14px', display: 'flex', gap: 8 }}>
                  <button type="submit" className="btn btn-primary btn-sm" disabled={uploading}>
                    {uploading ? 'Uploading & Extracting...' : 'Upload'}
                  </button>
                  <button
                    type="button"
                    className="btn btn-sm"
                    onClick={() => setShowUpload(false)}
                  >
                    Cancel
                  </button>
                </div>
              </form>
            )}

            <div className="card table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Patient</th>
                    <th>Filename</th>
                    <th>Type</th>
                    <th>Status</th>
                    <th>Uploaded</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.length === 0 ? (
                    <tr>
                      <td colSpan="7" style={{ color: 'var(--ink-subtle)' }}>
                        No documents found.
                      </td>
                    </tr>
                  ) : (
                    documents.map((doc) => {
                      const statusClass =
                        doc.extraction_status === 'completed'
                          ? 'badge-ok'
                          : doc.extraction_status === 'failed'
                          ? 'badge-fail'
                          : 'badge-warn';
                      return (
                        <tr key={doc.id}>
                          <td className="mono">#{doc.id}</td>
                          <td className="mono">#{doc.patient_id}</td>
                          <td style={{ fontWeight: 500 }}>{doc.original_filename}</td>
                          <td>{doc.document_type}</td>
                          <td>
                            <span className={`badge ${statusClass}`}>
                              {doc.extraction_status}
                            </span>
                          </td>
                          <td className="mono">
                            {doc.uploaded_at ? doc.uploaded_at.slice(0, 10) : '—'}
                          </td>
                          <td>
                            <div className="actions-row">
                              <button
                                className="btn btn-sm"
                                onClick={() =>
                                  openDocumentViewer(doc.id, doc.original_filename, 'documents')
                                }
                              >
                                <Eye size={13} /> View
                              </button>
                              <button
                                className="btn btn-sm"
                                onClick={() => openDocumentDetails(doc.id)}
                              >
                                <FileText size={13} /> Details
                              </button>
                              {doc.extraction_status !== 'completed' && (
                                <button
                                  className="btn btn-sm"
                                  onClick={() => handleReprocess(doc.id)}
                                >
                                  <RefreshCw size={13} /> Reprocess
                                </button>
                              )}
                              <button
                                className="btn btn-danger btn-sm"
                                onClick={() => handleDeleteDocument(doc.id)}
                              >
                                <Trash2 size={13} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {view === 'details' && (
          <DocumentDetails
            document={documentDetails}
            loading={detailsLoading}
            error={detailsError}
            backLabel={detailsReturnTo === 'history' ? 'Medical History' : 'Documents'}
            onBack={() => setView(detailsReturnTo)}
            onViewSource={() =>
              documentDetails &&
              openDocumentViewer(
                documentDetails.id,
                documentDetails.original_filename,
                'details'
              )
            }
          />
        )}

        {view === 'history' && (
          <MedicalHistoryView
            history={historyData}
            loading={historyLoading}
            error={historyError}
            onBack={() => setView('patients')}
            onOpenDocument={(docId) => openDocumentDetails(docId, 'history')}
          />
        )}

        {view === 'viewer' && viewerDoc && (
          <DocumentViewer
            documentId={viewerDoc.id}
            title={viewerDoc.title}
            returnLabel={
              viewerDoc.returnTo === 'details'
                ? 'Document Details'
                : viewerDoc.returnTo === 'documents'
                ? 'Documents'
                : 'Medical History'
            }
            onReturnToHistory={() => setView(viewerDoc.returnTo || 'history')}
          />
        )}

        {view === 'chat' && (
          <ChatbotView
            patients={patients}
            windows={chatWindows}
            activeWindowId={activeChatId}
            onSelectWindow={setActiveChatId}
            onNewWindow={handleNewChatWindow}
            onCloseWindow={handleCloseChatWindow}
            onUpdateWindow={handleUpdateChatWindow}
          />
        )}
      </main>
    </div>
  );
}
