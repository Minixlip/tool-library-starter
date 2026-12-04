import { useRef, useState } from "react";

import { askQuestion } from "../api/ask";
import type { AssistantMessage, ChatMessage } from "../types";

export function useChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const sending = useRef(false);
  const busy = messages.some((message) => message.role === "assistant" && message.status === "waiting");

  async function send(question: string) {
    question = question.trim();
    if (!question || sending.current) return;

    sending.current = true;
    const assistantId = crypto.randomUUID();
    setMessages((previous) => [
      ...previous,
      { id: crypto.randomUUID(), role: "user", text: question },
      { id: assistantId, role: "assistant", text: "", status: "waiting" },
    ]);

    function finish(update: Pick<AssistantMessage, "text" | "status" | "error">) {
      setMessages((previous) =>
        previous.map((message) =>
          message.role === "assistant" && message.id === assistantId ? { ...message, ...update } : message
        )
      );
    }

    try {
      const reply = await askQuestion(question);
      finish({ text: reply.answer, status: "done" });
    } catch (error) {
      finish({
        text: "",
        status: "error",
        error: error instanceof Error ? error.message : "The assistant could not answer. Please try again.",
      });
    } finally {
      sending.current = false;
    }
  }

  return { messages, busy, send };
}
