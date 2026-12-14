import React from 'react';
import { AlertTriangle, ArrowLeft } from 'lucide-react';

function sortEventsNewestFirst(events = []) {
  return [...events].sort((a, b) => {
    if (!a.event_date && !b.event_date) return 0;
    if (!a.event_date) return 1;
    if (!b.event_date) return -1;
    return new Date(b.event_date) - new Date(a.event_date);
  });
}

function EventCard({ event, isCritical, onOpenDocument }) {
  const docId = event?.sources?.[0]?.document_id;
  console.log(docId);
  const handleClick = () => {
    if (docId) {
      onOpenDocument(docId, event.title);
    }
  };

  return (
    <div
      className={`event-card ${isCritical ? 'is-critical' : ''} ${
        docId ? 'clickable' : ''
      }`}
      onClick={handleClick}
      title={docId ? 'Click to view extracted document details' : undefined}
    >
      <div className="event-top">
        <span className="event-title">{event.title}</span>
        <div className="event-meta">
          <span className="badge">{event.event_type}</span>
          <span className="mono">{event.event_date || 'Undated'}</span>
        </div>
      </div>
      {event.summary && <p className="event-summary">{event.summary}</p>}
      {event.clinical_significance && (
        <p className="event-summary" style={{ color: '#111827', fontWeight: 500 }}>
          {event.clinical_significance}
        </p>
      )}
    </div>
  );
}

export default function MedicalHistoryView({
  history,
  loading,
  error,
  onBack,
  onOpenDocument,
}) {
  if (loading) {
    return (
      <div className="card" style={{ padding: 28 }}>
        Generating structured medical history...
      </div>
    );
  }

  if (error) {
    return (
      <div>
        <div className="error-banner">{error}</div>
        <button className="btn" onClick={onBack}>
          <ArrowLeft size={14} /> Back to Patients
        </button>
      </div>
    );
  }

  if (!history) {
    return (
      <div className="card" style={{ padding: 28 }}>
        Select a patient and click <strong>Generate History</strong> to view their
        formatted clinical summary.
      </div>
    );
  }

  const info = history.patient_information || {};
  const critical = sortEventsNewestFirst(history.critical_findings || []);
  const timeline = sortEventsNewestFirst(
    history.medical_events?.length
      ? history.medical_events
      : history.other_findings || []
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Medical History Summary</h1>
          <p className="page-subtitle">
            Click any clinical event to view its extracted document details.
          </p>
        </div>
        <button className="btn" onClick={onBack}>
          <ArrowLeft size={14} /> Back to Patients
        </button>
      </div>

      <div className="report-sheet">
        <div className="patient-strip">
          <div>
            <div className="strip-label">Patient Name</div>
            <div className="strip-value">{info.patient_name || '—'}</div>
          </div>
          <div>
            <div className="strip-label">Age</div>
            <div className="strip-value mono">
              {info.age !== null && info.age !== undefined ? `${info.age} yrs` : '—'}
            </div>
          </div>
          <div>
            <div className="strip-label">Date of Birth</div>
            <div className="strip-value mono">{info.date_of_birth || '—'}</div>
          </div>
          <div>
            <div className="strip-label">Gender</div>
            <div className="strip-value">{info.gender || '—'}</div>
          </div>
        </div>

        <div className="section-heading critical">
          <AlertTriangle
            size={13}
            style={{ verticalAlign: 'text-bottom', marginRight: 6 }}
          />
          Critical Findings ({critical.length})
        </div>
        {critical.length === 0 ? (
          <p style={{ color: 'var(--ink-subtle)', fontSize: 13 }}>
            No critical findings documented.
          </p>
        ) : (
          critical.map((ev) => (
            <EventCard
              key={`crit-${ev.event_id}`}
              event={ev}
              isCritical
              onOpenDocument={onOpenDocument}
            />
          ))
        )}

        <div className="section-heading">
          Chronological Medical Events — Newest to Oldest ({timeline.length})
        </div>
        {timeline.length === 0 ? (
          <p style={{ color: 'var(--ink-subtle)', fontSize: 13 }}>
            No medical events recorded.
          </p>
        ) : (
          timeline.map((ev) => (
            <EventCard
              key={ev.event_id}
              event={ev}
              isCritical={ev.priority === 'critical'}
              onOpenDocument={onOpenDocument}
            />
          ))
        )}
      </div>
    </div>
  );
}
