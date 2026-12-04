import { useEffect, useRef, useState } from "react";

import { askQuestion } from "../api/ask";
import type { AssistantMessage, ChatMessage } from "../types";

const STALL_TIMEOUT_MS = 20_000;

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
    let timer: ReturnType<typeof setTimeout> | undefined;
    const restartTimer = () => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        controller.abort(new Error("The assistant stopped responding. Please try again."));
      }, STALL_TIMEOUT_MS);
    };
    restartTimer();
    const assistantId = crypto.randomUUID();
    setMessages((previous) => [
      ...previous,
      { id: crypto.randomUUID(), role: "user", text: question },
      { id: assistantId, role: "assistant", question, text: "", status: "waiting" },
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
          restartTimer();
          if (text) updateAnswer({ text, status: "streaming" });
        },
        (toolUsed) => updateAnswer({ toolUsed }),
      );
      if (!text.trim()) throw new Error("The assistant sent an empty answer. Please try again.");
      updateAnswer({ text, status: "done" });
    } catch (error) {
      const reason: unknown = controller.signal.aborted ? controller.signal.reason : error;
      if (reason instanceof Error && reason.name === "AbortError") {
        updateAnswer({ status: "stopped" });
      } else {
        updateAnswer({
          status: "error",
          error: reason instanceof Error ? reason.message : "The assistant could not answer. Please try again.",
        });
      }
    } finally {
      clearTimeout(timer);
      activeRequest.current = null;
    }
  }

  return { messages, busy, send, stop: () => activeRequest.current?.abort() };
}
