import { apiPost } from "./client";

export function askQuestion(question: string) {
  return apiPost<{ answer: string }>("/api/ask", { question });
}
