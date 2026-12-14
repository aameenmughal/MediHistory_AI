import React, { useState } from 'react';
import { Plus, X, Send } from 'lucide-react';
import { api } from '../api';

export default function ChatbotView({
  patients,
  windows,
  activeWindowId,
  onSelectWindow,
  onNewWindow,
  onCloseWindow,
  onUpdateWindow,
}) {
  const [input, setInput] = useState('');
  const [sending, setSending] = useState(false);

  const activeWindow = windows.find((w) => w.id === activeWindowId) || windows[0];

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim() || !activeWindow?.patientId || sending) return;

    const question = input.trim();
    setInput('');
    const userMsg = { role: 'user', text: question };
    onUpdateWindow(activeWindow.id, {
      messages: [...activeWindow.messages, userMsg],
    });

    setSending(true);
    try {
      const res = await api.chatWithPatient(activeWindow.patientId, question);
      const botMsg = {
        role: 'bot',
        text: res.answer,
        sources: res.sources || [],
      };
      onUpdateWindow(activeWindow.id, (prev) => ({
        messages: [...prev.messages, botMsg],
      }));
    } catch (err) {
      onUpdateWindow(activeWindow.id, (prev) => ({
        messages: [
          ...prev.messages,
          { role: 'bot', text: `Error: ${err.message}` },
        ],
      }));
    } finally {
      setSending(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Clinical AI Assistant</h1>
          <p className="page-subtitle">
            Semantic search over patient records. Switch or open multiple chat windows.
          </p>
        </div>
      </div>

      <div className="chat-shell">
        <div className="chat-tabs">
          {windows.map((win) => {
            const p = patients.find((pt) => pt.id === Number(win.patientId));
            const label = p ? `${p.full_name} (#${p.id})` : win.title;
            return (
              <div
                key={win.id}
                className={`chat-tab ${win.id === activeWindow?.id ? 'active' : ''}`}
                onClick={() => onSelectWindow(win.id)}
              >
                <span>{label}</span>
                {windows.length > 1 && (
                  <X
                    size={13}
                    onClick={(e) => {
                      e.stopPropagation();
                      onCloseWindow(win.id);
                    }}
                  />
                )}
              </div>
            );
          })}
          <button
            className="btn btn-sm"
            onClick={() => onNewWindow(patients[0]?.id || '')}
            title="New Chat Window"
          >
            <Plus size={13} /> New Chat
          </button>
        </div>

        {activeWindow && (
          <>
            <div
              style={{
                padding: '8px 14px',
                borderBottom: '1px solid var(--border)',
                display: 'flex',
                alignItems: 'center',
                gap: 10,
                background: '#ffffff',
              }}
            >
              <label style={{ fontSize: 12, fontWeight: 600, color: 'var(--ink-muted)' }}>
                Patient:
              </label>
              <select
                value={activeWindow.patientId}
                onChange={(e) =>
                  onUpdateWindow(activeWindow.id, {
                    patientId: Number(e.target.value),
                  })
                }
                style={{
                  padding: '4px 8px',
                  borderRadius: 6,
                  border: '1px solid var(--border-strong)',
                  fontSize: 12.5,
                }}
              >
                <option value="">Select patient...</option>
                {patients.map((p) => (
                  <option key={p.id} value={p.id}>
                    #{p.id} — {p.full_name}
                  </option>
                ))}
              </select>
            </div>

            <div className="chat-messages">
              {activeWindow.messages.length === 0 ? (
                <div style={{ color: 'var(--ink-subtle)', fontSize: 13 }}>
                  Ask a clinical question about this patient (e.g. &ldquo;What medications
                  is the patient prescribed?&rdquo; or &ldquo;Any abnormal lab results?&rdquo;).
                </div>
              ) : (
                activeWindow.messages.map((m, i) => (
                  <div
                    key={i}
                    className={`msg ${m.role === 'user' ? 'msg-user' : 'msg-bot'}`}
                  >
                    {m.text}
                  </div>
                ))
              )}
            </div>

            <form className="chat-input-bar" onSubmit={handleSend}>
              <input
                type="text"
                placeholder={
                  activeWindow.patientId
                    ? 'Ask about patient records...'
                    : 'Select a patient above first...'
                }
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={!activeWindow.patientId || sending}
              />
              <button
                type="submit"
                className="btn btn-primary"
                disabled={!activeWindow.patientId || sending || !input.trim()}
              >
                <Send size={14} /> {sending ? 'Thinking...' : 'Send'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
