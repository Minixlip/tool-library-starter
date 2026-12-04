import { toApiError } from "./client";

const STREAM_ERROR = "\n[[stream-error]]";

function visibleText(text: string) {
  // Keep a possible marker suffix out of the UI even when it spans several chunks.
  for (let length = STREAM_ERROR.length; length > 0; length--) {
    if (text.endsWith(STREAM_ERROR.slice(0, length))) return text.slice(0, -length);
  }
  return text;
}

export async function askQuestion(
  question: string,
  signal: AbortSignal,
  onText: (text: string) => void,
  onToolUsed: (tool: string) => void,
) {
  const response = await fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
    signal,
  });
  if (!response.ok) {
    const fallback = response.status >= 500
      ? "The assistant is temporarily unavailable. Please try again."
      : undefined;
    throw await toApiError(response, fallback);
  }
  if (!response.body) throw new Error("The assistant didn't send a response body.");
  const toolUsed = response.headers.get("X-Tool-Used");
  if (toolUsed) onToolUsed(toolUsed);

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let text = "";
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      text += decoder.decode(value, { stream: true });
      onText(visibleText(text));
    }
    text += decoder.decode();
    if (text.endsWith(STREAM_ERROR)) {
      onText(text.slice(0, -STREAM_ERROR.length));
      throw new Error("The answer was cut off. Please try again.");
    }
    return text;
  } finally {
    reader.releaseLock();
  }
}
