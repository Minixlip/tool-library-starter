import { useState } from "react";

interface Props {
  busy: boolean;
  onSend: (question: string) => void;
  onStop: () => void;
}

export function ChatForm({ busy, onSend, onStop }: Props) {
  const [question, setQuestion] = useState("");

  return (
    <form
      className="composer"
      onSubmit={(event) => {
        event.preventDefault();
        const submitted = question.trim();
        if (!submitted || busy) return;
        onSend(submitted);
        setQuestion("");
      }}
    >
      <label htmlFor="question">Your question</label>
      <div className="composer-actions">
        <input
          id="question"
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Ask about a tool or loan"
          maxLength={500}
        />
        <button type="submit" disabled={busy || !question.trim()}>Send</button>
        {busy && <button className="secondary" type="button" onClick={onStop}>Stop</button>}
      </div>
    </form>
  );
}
