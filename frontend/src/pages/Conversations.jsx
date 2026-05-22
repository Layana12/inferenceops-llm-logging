import { useEffect, useState } from "react";
import { ExternalLink, RefreshCw } from "lucide-react";
import { api } from "../api.js";

export default function Conversations({ onOpen }) {
  const [conversations, setConversations] = useState([]);
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    const rows = await api.conversations();
    setConversations(rows);
    setLoading(false);
  }

  useEffect(() => {
    load().catch(() => setLoading(false));
  }, []);

  return (
    <section className="page">
      <header className="page-header">
        <div>
          <p className="eyebrow">Session memory</p>
          <h1>Conversations</h1>
        </div>
        <button className="secondary" onClick={load}>
          <RefreshCw size={16} />
          Refresh
        </button>
      </header>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Title</th>
              <th>Status</th>
              <th>Updated</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan="4">Loading conversations...</td></tr>}
            {!loading && conversations.length === 0 && <tr><td colSpan="4">No conversations yet.</td></tr>}
            {conversations.map((conversation) => (
              <tr key={conversation.id}>
                <td>{conversation.title}</td>
                <td><span className={`status ${conversation.status}`}>{conversation.status}</span></td>
                <td>{new Date(conversation.updated_at).toLocaleString()}</td>
                <td>
                  <button className="icon-button" onClick={() => onOpen(conversation.id)} title="Resume conversation">
                    <ExternalLink size={16} />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
