import { useEffect, useRef, useState } from "react";

import { askQuestion } from "../api/ask";
import type { AssistantMessage, ChatMessage } from "../types";

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const activeRequest = useRef<AbortController | null>(null);
  const busy = messages.some((message) =>
    message.role === "assistant" && (message.status === "waiting" || message.status === "streaming")
  );

  useEffect(() => () => activeRequest.current?.abort(), []);

  async function send(question: string) {
    question = question.trim();
    if (!question || activeRequest.current) return;

    const controller = new AbortController();
    activeRequest.current = controller;
    const assistantId = crypto.randomUUID();
    setMessages((previous) => [
      ...previous,
      { id: crypto.randomUUID(), role: "user", text: question },
      { id: assistantId, role: "assistant", text: "", status: "waiting" },
    ]);

    function updateAnswer(update: Partial<Pick<AssistantMessage, "text" | "status" | "error" | "toolUsed">>) {
      setMessages((previous) =>
        previous.map((message) =>
          message.role === "assistant" && message.id === assistantId ? { ...message, ...update } : message
        )
      );
    }

    try {
      const text = await askQuestion(
        question,
        controller.signal,
        (text) => {
          if (text) updateAnswer({ text, status: "streaming" });
        },
        (toolUsed) => updateAnswer({ toolUsed }),
      );
      updateAnswer({ text, status: "done" });
    } catch (error) {
      if (controller.signal.aborted || (error instanceof Error && error.name === "AbortError")) {
        updateAnswer({ status: "stopped" });
      } else {
        updateAnswer({
          status: "error",
          error: error instanceof Error ? error.message : "The assistant could not answer. Please try again.",
        });
      }
    } finally {
      activeRequest.current = null;
    }
  }

  return { messages, busy, send, stop: () => activeRequest.current?.abort() };
}
