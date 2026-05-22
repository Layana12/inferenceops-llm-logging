import { useEffect, useState } from "react";
import { Activity, MessageSquareText, PanelsTopLeft } from "lucide-react";
import Chat from "./pages/Chat.jsx";
import Conversations from "./pages/Conversations.jsx";
import Dashboard from "./pages/Dashboard.jsx";

const tabs = [
  { id: "chat", label: "Chat", icon: MessageSquareText },
  { id: "conversations", label: "Conversations", icon: PanelsTopLeft },
  { id: "dashboard", label: "Dashboard", icon: Activity },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("chat");
  const [conversationId, setConversationId] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    document.title = "InferenceOps";
  }, []);

  const openConversation = (id) => {
    setConversationId(id);
    setActiveTab("chat");
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">IO</span>
          <div>
            <strong>InferenceOps</strong>
            <small>LLM pipeline cockpit</small>
          </div>
        </div>
        <nav>
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button key={tab.id} className={activeTab === tab.id ? "active" : ""} onClick={() => setActiveTab(tab.id)}>
                <Icon size={18} />
                {tab.label}
              </button>
            );
          })}
        </nav>
      </aside>

      <main>
        {activeTab === "chat" && (
          <Chat
            conversationId={conversationId}
            setConversationId={setConversationId}
            onConversationChanged={() => setRefreshKey((key) => key + 1)}
          />
        )}
        {activeTab === "conversations" && (
          <Conversations key={refreshKey} onOpen={openConversation} />
        )}
        {activeTab === "dashboard" && <Dashboard />}
      </main>
    </div>
  );
}
