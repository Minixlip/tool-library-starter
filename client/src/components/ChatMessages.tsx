import type { ChatMessage } from "../types";

export function ChatMessages({ messages }: { messages: ChatMessage[] }) {
  return (
    <ol className="messages" aria-label="Conversation">
      {messages.map((message) => (
        <li className={`message ${message.role}`} key={message.id}>
          <strong>{message.role === "user" ? "You" : "Tool Library"}</strong>
          {message.text && <p>{message.text}</p>}
          {message.role === "assistant" && message.toolUsed && (
            <small>Checked live data</small>
          )}
          {message.role === "assistant" && message.status === "waiting" && (
            <p role="status">Waiting for an answer…</p>
          )}
          {message.role === "assistant" && message.status === "stopped" && (
            <p role="status">Answer stopped.</p>
          )}
          {message.role === "assistant" && message.error && (
            <p role="alert">{message.error}</p>
          )}
        </li>
      ))}
    </ol>
  );
}
