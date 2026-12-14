import React, { useEffect, useState } from 'react';
import { ZoomIn, ZoomOut, RotateCcw, ArrowLeft } from 'lucide-react';
import { api } from '../api';

export default function DocumentViewer({
  documentId,
  title,
  returnLabel = 'Medical History',
  onReturnToHistory,
}) {
  const [zoom, setZoom] = useState(1);
  const [blobUrl, setBlobUrl] = useState('');
  const [isPdf, setIsPdf] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    let createdUrl = '';

    setError('');
    setBlobUrl('');
    fetch(api.getDocumentFileUrl(documentId))
      .then(async (res) => {
        if (!res.ok) throw new Error(`Failed to load document (${res.status})`);
        const contentType = res.headers.get('content-type') || '';
        const blob = await res.blob();
        if (!active) return;
        createdUrl = URL.createObjectURL(blob);
        setIsPdf(contentType.includes('pdf') || blob.type.includes('pdf'));
        setBlobUrl(createdUrl);
      })
      .catch((err) => {
        if (active) setError(err.message);
      });

    return () => {
      active = false;
      if (createdUrl) URL.revokeObjectURL(createdUrl);
    };
  }, [documentId]);

  const zoomIn = (e) => {
    e.stopPropagation();
    setZoom((z) => Math.min(3, +(z + 0.25).toFixed(2)));
  };

  const zoomOut = (e) => {
    e.stopPropagation();
    setZoom((z) => Math.max(0.5, +(z - 0.25).toFixed(2)));
  };

  const resetZoom = (e) => {
    e.stopPropagation();
    setZoom(1);
  };

  return (
    <div className="viewer-shell">
      <div className="viewer-toolbar">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <button className="btn btn-sm" onClick={onReturnToHistory}>
            <ArrowLeft size={13} /> {returnLabel}
          </button>
          <span style={{ fontWeight: 600, fontSize: 13 }}>
            Reference Document <span className="mono">#{documentId}</span>
            {title ? ` — ${title}` : ''}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{ fontSize: 12, color: 'var(--ink-subtle)', marginRight: 8 }}>
            Click anywhere on document to return
          </span>
          <button className="btn btn-sm" onClick={zoomOut} title="Zoom Out">
            <ZoomOut size={13} />
          </button>
          <span className="mono" style={{ fontSize: 12, minWidth: 44, textAlign: 'center' }}>
            {Math.round(zoom * 100)}%
          </span>
          <button className="btn btn-sm" onClick={zoomIn} title="Zoom In">
            <ZoomIn size={13} />
          </button>
          <button className="btn btn-sm" onClick={resetZoom} title="Reset Zoom">
            <RotateCcw size={13} />
          </button>
        </div>
      </div>

      <div
        className="viewer-canvas"
        onClick={onReturnToHistory}
        title={`Click anywhere on the document to return to ${returnLabel}`}
      >
        {error ? (
          <div className="error-banner">{error}</div>
        ) : !blobUrl ? (
          <div style={{ color: '#cbd5e1', fontSize: 13 }}>Loading document...</div>
        ) : isPdf ? (
          <iframe
            src={blobUrl}
            title={`Document ${documentId}`}
            style={{
              width: `${800 * zoom}px`,
              height: `${1000 * zoom}px`,
              border: 'none',
              background: '#ffffff',
              boxShadow: '0 10px 30px rgba(0, 0, 0, 0.35)',
              pointerEvents: 'none',
            }}
          />
        ) : (
          <img
            src={blobUrl}
            alt={`Document ${documentId}`}
            style={{
              maxWidth: zoom === 1 ? '100%' : 'none',
              transform: `scale(${zoom})`,
            }}
          />
        )}
      </div>
    </div>
  );
}
