import { ChatForm } from "./components/ChatForm";
import { ChatMessages } from "./components/ChatMessages";
import { useChat } from "./hooks/useChat";
import "./chat.css";

function App() {
  const { messages, busy, send, stop } = useChat();

  return (
    <main className="page">
      <h1>Neighbourhood Tool Library</h1>
      <ChatMessages messages={messages} busy={busy} onRetry={(question) => void send(question)} />
      <ChatForm busy={busy} onSend={(question) => void send(question)} onStop={stop} />
    </main>
  );
}

export default App;
