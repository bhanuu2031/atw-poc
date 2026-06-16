import React, { useState, useEffect, useRef, useCallback } from 'react';
import axios from 'axios';

const API = 'http://localhost:8000';

const QUICK_PROMPTS = [
  'Who are my at-risk dealers?',
  'Show all Platinum tier dealers',
  'Compare DLR-001 and DLR-003',
  'What is the portfolio average score?',
  'Which dealer has the best payment health?',
  'Summarise the dealer portfolio',
];

// Lightweight markdown → JSX (bold + bullets)
function renderMarkdown(text) {
  if (!text) return null;
  const lines = text.split('\n');
  return lines.map((line, i) => {
    // Bullet
    if (line.match(/^[-*•]\s/)) {
      const content = line.replace(/^[-*•]\s/, '');
      return <li key={i} dangerouslySetInnerHTML={{ __html: formatInline(content) }} />;
    }
    // Numbered
    if (line.match(/^\d+\.\s/)) {
      const content = line.replace(/^\d+\.\s/, '');
      return <li key={i} dangerouslySetInnerHTML={{ __html: formatInline(content) }} />;
    }
    // Heading
    if (line.startsWith('### ') || line.startsWith('## ') || line.startsWith('# ')) {
      const content = line.replace(/^#+\s/, '');
      return <strong key={i} style={{ display: 'block', marginTop: 8, color: '#e2e8f0' }}>{content}</strong>;
    }
    // Empty line
    if (line.trim() === '') return <br key={i} />;
    return <span key={i} style={{ display: 'block' }} dangerouslySetInnerHTML={{ __html: formatInline(line) }} />;
  });
}

function formatInline(text) {
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/`(.*?)`/g, '<code>$1</code>');
}

export default function ChatInterface({ selectedDealer }) {
  const [messages, setMessages]   = useState([]);
  const [input, setInput]         = useState('');
  const [loading, setLoading]     = useState(false);
  const [sessionId]               = useState(() => `session-${Date.now()}`);
  const messagesEndRef             = useRef(null);
  const textareaRef                = useRef(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => { scrollToBottom(); }, [messages, loading, scrollToBottom]);

  const sendMessage = useCallback(async (text) => {
    const msg = text.trim();
    if (!msg || loading) return;

    setMessages(prev => [...prev, { role: 'user', content: msg }]);
    setInput('');
    setLoading(true);

    try {
      const res = await axios.post(`${API}/api/chat`, {
        session_id: sessionId,
        message: msg,
      });
      setMessages(prev => [...prev, { role: 'agent', content: res.data.reply }]);
    } catch (err) {
      const errMsg = err.response?.data?.detail || 'Failed to reach the agent. Is the backend running?';
      setMessages(prev => [...prev, { role: 'agent', content: `⚠️ ${errMsg}`, isError: true }]);
    } finally {
      setLoading(false);
    }
  }, [loading, sessionId]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage(input);
    }
  };

  // Auto-prompt when a dealer is selected in the dashboard
  useEffect(() => {
    if (selectedDealer) {
      sendMessage(`Tell me about ${selectedDealer.dealer_name} (${selectedDealer.dealer_id})`);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedDealer?.dealer_id]);

  return (
    <div className="chat-wrap">
      {/* Messages */}
      <div className="chat-messages" id="chat-messages-container">
        {messages.length === 0 && !loading && (
          <div className="chat-empty">
            <div className="chat-empty-icon">🤖</div>
            <h3>Dealer Intelligence Agent</h3>
            <p>Ask me anything about your dealer network health, scores, or performance.</p>
          </div>
        )}

        {messages.map((m, i) => (
          <div
            key={i}
            className={`chat-bubble-wrap ${m.role}`}
            id={`chat-msg-${i}`}
            style={{ animationDelay: `${Math.min(i * 0.05, 0.3)}s` }}
          >
            <div className={`chat-avatar ${m.role}`}>
              {m.role === 'user' ? '👤' : '🤖'}
            </div>
            <div className={`chat-bubble ${m.role}${m.isError ? ' error' : ''}`}>
              {m.role === 'agent'
                ? <div>{renderMarkdown(m.content)}</div>
                : m.content
              }
            </div>
          </div>
        ))}

        {loading && (
          <div className="chat-bubble-wrap agent animate-fade-in">
            <div className="chat-avatar agent">🤖</div>
            <div className="typing-indicator">
              <div className="typing-dot" />
              <div className="typing-dot" />
              <div className="typing-dot" />
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Quick prompt chips */}
      {messages.length === 0 && (
        <div className="quick-prompts" id="quick-prompts-row">
          {QUICK_PROMPTS.map((p, i) => (
            <button
              key={i}
              className="quick-prompt-chip"
              id={`quick-prompt-${i}`}
              onClick={() => sendMessage(p)}
              disabled={loading}
            >
              {p}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div className="chat-input-row">
        <textarea
          ref={textareaRef}
          id="chat-input"
          className="chat-textarea"
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask about dealer health, scores, risk flags…"
          rows={1}
          disabled={loading}
        />
        <button
          id="chat-send-btn"
          className="chat-send-btn"
          onClick={() => sendMessage(input)}
          disabled={loading || !input.trim()}
          title="Send message"
        >
          ➤
        </button>
      </div>
    </div>
  );
}
