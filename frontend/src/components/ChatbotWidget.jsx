import { useEffect, useRef, useState } from 'react';
import { Button, Form } from 'react-bootstrap';

import { aiApi } from '@api/ai.api';
import { useAuth } from '@/context/AuthContext.jsx';

const GREETING = {
  role: 'assistant',
  content:
    "Hi! I'm your SmartHire assistant. Ask me about résumés, jobs, cover letters, " +
    'interviews, or anything about using the app.',
};

const SUGGESTIONS = [
  'How do I improve my résumé?',
  'Help me write a cover letter',
  'How do job alerts work?',
];

/** Render **bold** segments and preserve newlines, without dangerouslySetInnerHTML. */
function RichText({ text }) {
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g);
  return (
    <span style={{ whiteSpace: 'pre-wrap' }}>
      {parts.map((p, i) =>
        p.startsWith('**') && p.endsWith('**')
          ? <strong key={i}>{p.slice(2, -2)}</strong>
          : <span key={i}>{p}</span>,
      )}
    </span>
  );
}

function TypingDots() {
  return (
    <span className="d-inline-flex gap-1 align-items-center">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="spinner-grow spinner-grow-sm text-secondary"
          style={{ width: 7, height: 7, animationDelay: `${i * 0.15}s` }}
        />
      ))}
    </span>
  );
}

/**
 * Floating AI assistant. Always available in the bottom-right corner of the
 * authenticated app. Sends the recent transcript to /ai/chat/ and renders a
 * smooth, role-aware conversation.
 */
export default function ChatbotWidget() {
  const { user } = useAuth();
  const [open, setOpen]       = useState(false);
  const [messages, setMsgs]   = useState([GREETING]);
  const [input, setInput]     = useState('');
  const [loading, setLoading] = useState(false);

  const bodyRef = useRef(null);
  const inputRef = useRef(null);

  // Auto-scroll to the latest message.
  useEffect(() => {
    if (bodyRef.current) bodyRef.current.scrollTop = bodyRef.current.scrollHeight;
  }, [messages, loading, open]);

  // Focus the input when the panel opens.
  useEffect(() => {
    if (open) setTimeout(() => inputRef.current?.focus(), 50);
  }, [open]);

  // Only render for signed-in users.
  if (!user) return null;

  const send = async (textArg) => {
    const text = (textArg ?? input).trim();
    if (!text || loading) return;

    const next = [...messages, { role: 'user', content: text }];
    setMsgs(next);
    setInput('');
    setLoading(true);
    try {
      const { data } = await aiApi.chat({
        messages: next.filter((m) => m.role !== 'system').slice(-12),
      });
      setMsgs((prev) => [...prev, { role: 'assistant', content: data.reply }]);
    } catch (err) {
      const detail = err.response?.status === 429
        ? "You're sending messages a little fast — give me a moment and try again."
        : 'Sorry, I had trouble responding just now. Please try again.';
      setMsgs((prev) => [...prev, { role: 'assistant', content: detail }]);
    } finally {
      setLoading(false);
    }
  };

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  const reset = () => setMsgs([GREETING]);
  const showSuggestions = messages.length === 1 && !loading;

  return (
    <>
      {/* Chat panel */}
      {open && (
        <div
          className="shadow-lg bg-white d-flex flex-column"
          style={{
            position: 'fixed', bottom: 92, right: 24, zIndex: 1080,
            width: 'min(380px, calc(100vw - 32px))', height: 'min(560px, calc(100vh - 140px))',
            borderRadius: 16, overflow: 'hidden', border: '1px solid rgba(0,0,0,.08)',
          }}
          role="dialog"
          aria-label="SmartHire assistant"
        >
          {/* Header */}
          <div className="d-flex align-items-center justify-content-between px-3 py-2 text-white"
               style={{ background: 'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>
            <div className="d-flex align-items-center gap-2">
              <span className="d-inline-flex align-items-center justify-content-center rounded-circle bg-white bg-opacity-25"
                    style={{ width: 32, height: 32 }}>
                <i className="bi bi-stars" />
              </span>
              <div className="lh-1">
                <div className="fw-semibold">SmartHire Assistant</div>
                <small className="opacity-75">Always here to help</small>
              </div>
            </div>
            <div className="d-flex align-items-center gap-1">
              <Button variant="link" size="sm" className="text-white p-1" title="Clear chat"
                      onClick={reset}>
                <i className="bi bi-arrow-counterclockwise" />
              </Button>
              <Button variant="link" size="sm" className="text-white p-1" title="Close"
                      onClick={() => setOpen(false)}>
                <i className="bi bi-x-lg" />
              </Button>
            </div>
          </div>

          {/* Messages */}
          <div ref={bodyRef} className="flex-grow-1 overflow-auto px-3 py-3"
               style={{ background: '#f7f7fb' }}>
            {messages.map((m, i) => (
              <div key={i}
                   className={`d-flex mb-2 ${m.role === 'user' ? 'justify-content-end' : 'justify-content-start'}`}>
                <div
                  className={`px-3 py-2 small ${m.role === 'user' ? 'text-white' : 'bg-white border'}`}
                  style={{
                    maxWidth: '82%', borderRadius: 14,
                    borderBottomRightRadius: m.role === 'user' ? 4 : 14,
                    borderBottomLeftRadius:  m.role === 'user' ? 14 : 4,
                    background: m.role === 'user' ? '#4f46e5' : undefined,
                  }}
                >
                  <RichText text={m.content} />
                </div>
              </div>
            ))}

            {loading && (
              <div className="d-flex justify-content-start mb-2">
                <div className="px-3 py-2 bg-white border" style={{ borderRadius: 14 }}>
                  <TypingDots />
                </div>
              </div>
            )}

            {showSuggestions && (
              <div className="d-flex flex-wrap gap-2 mt-2">
                {SUGGESTIONS.map((s) => (
                  <Button key={s} size="sm" variant="outline-primary"
                          className="rounded-pill" onClick={() => send(s)}>
                    {s}
                  </Button>
                ))}
              </div>
            )}
          </div>

          {/* Composer */}
          <div className="border-top p-2 bg-white">
            <div className="d-flex align-items-end gap-2">
              <Form.Control
                as="textarea" rows={1} ref={inputRef}
                value={input} placeholder="Type a message…"
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={onKeyDown}
                style={{ resize: 'none', maxHeight: 120 }}
              />
              <Button onClick={() => send()} disabled={!input.trim() || loading}
                      className="d-inline-flex align-items-center justify-content-center"
                      style={{ width: 40, height: 38, flexShrink: 0 }}>
                <i className="bi bi-send-fill" />
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Floating action button */}
      <Button
        onClick={() => setOpen((v) => !v)}
        className="shadow-lg d-inline-flex align-items-center justify-content-center"
        title={open ? 'Close assistant' : 'Chat with SmartHire Assistant'}
        style={{
          position: 'fixed', bottom: 24, right: 24, zIndex: 1080,
          width: 60, height: 60, borderRadius: '50%', border: 'none',
          background: 'linear-gradient(135deg,#4f46e5,#7c3aed)', fontSize: 24,
        }}
      >
        <i className={`bi ${open ? 'bi-x-lg' : 'bi-chat-dots-fill'}`} />
      </Button>
    </>
  );
}
