import { useEffect, useRef, useState } from "react";
import { CircleStop, Loader2, Send, Sparkles } from "lucide-react";
import { api } from "../api.js";

export default function Chat({ conversationId, setConversationId, onConversationChanged }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const bottomRef = useRef(null);

  useEffect(() => {
    async function loadConversation() {
      if (!conversationId) {
        setMessages([]);
        return;
      }
      const detail = await api.conversation(conversationId);
      setMessages(detail.messages);
    }
    loadConversation().catch((err) => setError(err.message));
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function sendMessage(event) {
    event.preventDefault();
    const text = input.trim();
    if (!text || loading) return;

    setError("");
    setInput("");
    setLoading(true);
    setMessages((items) => [...items, { id: `local-${Date.now()}`, role: "user", content: text }]);
    try {
      const response = await api.chat({ message: text, conversation_id: conversationId });
      setConversationId(response.conversation_id);
      setMessages((items) => [...items, { id: response.message_id, role: "assistant", content: response.response }]);
      onConversationChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function cancelConversation() {
    if (!conversationId) return;
    await api.cancelConversation(conversationId);
    onConversationChanged();
  }

  function newConversation() {
    setConversationId(null);
    setMessages([]);
    setError("");
  }

  return (
    <section className="page chat-page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Multi-turn assistant</p>
          <h1>Chat workspace</h1>
        </div>
        <div className="header-actions">
          <button className="secondary" onClick={newConversation}>New</button>
          <button className="danger" onClick={cancelConversation} disabled={!conversationId}>
            <CircleStop size={16} />
            Cancel
          </button>
        </div>
      </header>

      <div className="chat-layout">
        <div className="message-pane">
          {messages.length === 0 && (
            <div className="empty-state">
              <Sparkles size={28} />
              <h2>Start a conversation</h2>
              <p>Ask a question and the inference metadata will be captured automatically.</p>
            </div>
          )}
          {messages.map((message) => (
            <article key={message.id} className={`message ${message.role}`}>
              <span>{message.role}</span>
              <p>{message.content}</p>
            </article>
          ))}
          {loading && (
            <article className="message assistant pending">
              <span>assistant</span>
              <p><Loader2 size={16} className="spin" /> Thinking...</p>
            </article>
          )}
          <div ref={bottomRef} />
        </div>

        <form className="composer" onSubmit={sendMessage}>
          {error && <div className="error">{error}</div>}
          <textarea value={input} onChange={(event) => setInput(event.target.value)} placeholder="Ask anything..." />
          <button type="submit" disabled={loading || !input.trim()}>
            <Send size={17} />
            Send
          </button>
        </form>
      </div>
    </section>
  );
}
