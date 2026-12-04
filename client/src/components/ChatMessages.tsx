import { useEffect, useRef } from "react";

import type { ChatMessage } from "../types";

interface Props {
  messages: ChatMessage[];
  busy: boolean;
  onRetry: (question: string) => void;
}

export function ChatMessages({ messages, busy, onRetry }: Props) {
  const end = useRef<HTMLLIElement>(null);
  useEffect(() => {
    if (messages.length) end.current?.scrollIntoView({ block: "nearest" });
  }, [messages]);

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
            <>
              <p role="alert">{message.error}</p>
              <button
                className="secondary retry"
                type="button"
                disabled={busy}
                onClick={() => onRetry(message.question)}
              >
                Try again
              </button>
            </>
          )}
        </li>
      ))}
      <li className="message-end" ref={end} aria-hidden="true" />
    </ol>
  );
}
