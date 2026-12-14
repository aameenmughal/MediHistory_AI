import React from 'react';
import { ArrowLeft, Eye } from 'lucide-react';

const formatLabel = (value) =>
  value
    .replace(/_/g, ' ')
    .replace(/\b\w/g, (letter) => letter.toUpperCase());

function DetailsGrid({ values }) {
  const fields = Object.entries(values || {}).filter(
    ([, value]) => value !== null && value !== undefined && value !== ''
  );

  if (fields.length === 0) {
    return <p className="document-details-empty">No details extracted.</p>;
  }

  return (
    <dl className="document-details-grid">
      {fields.map(([key, value]) => (
        <div className="document-detail-field" key={key}>
          <dt>{formatLabel(key)}</dt>
          <dd>{typeof value === 'boolean' ? (value ? 'Yes' : 'No') : String(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

function DetailSection({ title, entries }) {
  if (!entries?.length) return null;

  return (
    <section>
      <h2 className="section-heading">{title} ({entries.length})</h2>
      <div className="document-details-list">
        {entries.map((entry, index) => (
          <div className="document-details-card" key={`${title}-${index}`}>
            {entries.length > 1 && (
              <h3>{entry.medicine_name || entry.condition_name || `${title} ${index + 1}`}</h3>
            )}
            <DetailsGrid values={entry} />
          </div>
        ))}
      </div>
    </section>
  );
}

export default function DocumentDetails({
  document,
  loading,
  error,
  backLabel = 'Documents',
  onBack,
  onViewSource,
}) {
  if (loading) {
    return (
      <div>
        <div className="card document-details-state">Loading extracted document details...</div>
        <button className="btn" onClick={onBack}>
          <ArrowLeft size={14} /> Back to {backLabel}
        </button>
      </div>
    );
  }

  if (error || !document) {
    return (
      <div>
        {error && <div className="error-banner">{error}</div>}
        {!error && <div className="error-banner">Document details are unavailable.</div>}
        <button className="btn" onClick={onBack}>
          <ArrowLeft size={14} /> Back to {backLabel}
        </button>
      </div>
    );
  }

  const extracted = document.normalized_data || {};
  const arrays = Object.entries(extracted).filter(([, value]) => Array.isArray(value));
  const objects = Object.entries(extracted).filter(
    ([, value]) => value && typeof value === 'object' && !Array.isArray(value)
  );

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">{document.original_filename}</h1>
          <p className="page-subtitle">
            {document.document_type} · Patient #{document.patient_id}
            {document.uploaded_at ? ` · Uploaded ${document.uploaded_at.slice(0, 10)}` : ''}
          </p>
        </div>
        <div className="actions-row">
          <button className="btn" onClick={onBack}>
            <ArrowLeft size={14} /> Back to {backLabel}
          </button>
          <button className="btn btn-primary" onClick={onViewSource}>
            <Eye size={14} /> View Original
          </button>
        </div>
      </div>

      <div className="report-sheet document-details-sheet">
        <div className="document-details-meta">
          <div>
            <span className="strip-label">Extraction Status</span>
            <strong>{document.extraction_status}</strong>
          </div>
          {objects.map(([section, values]) => (
            <div className="document-details-section" key={section}>
              <h2 className="section-heading">{formatLabel(section)}</h2>
              <DetailsGrid values={values} />
            </div>
          ))}
          {arrays.map(([section, entries]) => (
            <DetailSection
              key={section}
              title={formatLabel(section)}
              entries={entries}
            />
          ))}
          {objects.length === 0 && arrays.length === 0 && (
            <p className="document-details-empty">
              {document.extraction_status === 'completed'
                ? 'No extracted details are available for this document.'
                : 'Details will be available after this document has been extracted.'}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
