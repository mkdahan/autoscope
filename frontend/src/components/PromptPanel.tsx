import { useState } from "react";

const TARGETS = [
  { id: "chatgpt", name: "ChatGPT", url: "https://chatgpt.com/" },
  { id: "claude", name: "Claude", url: "https://claude.ai/" },
  { id: "gemini", name: "Gemini", url: "https://gemini.google.com/" },
  { id: "perplexity", name: "Perplexity", url: "https://www.perplexity.ai/" },
  { id: "deepseek", name: "DeepSeek", url: "https://chat.deepseek.com/" },
  { id: "qwen", name: "Qwen", url: "https://chat.qwen.ai/" },
  { id: "mistral", name: "Le Chat", url: "https://chat.mistral.ai/" },
];

export function PromptPanel(props: {
  prompt: string;
  priorities: string;
  onPriorities: (v: string) => void;
  onCopied?: () => void;
  onGoChat?: () => void;
}) {
  const [copied, setCopied] = useState(false);
  const [nextChat, setNextChat] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(props.prompt);
    setCopied(true);
    setNextChat(true);
    props.onCopied?.();
    setTimeout(() => setCopied(false), 1600);
  }

  return (
    <div id="prompt-panel">
      <p className="lede">
        מעתיקים את הטקסט, פותחים LLM חינמי, ומדביקים. הפרומפט כולל את נתוני הלוחית
        ושאלות חובה למוכר, למוסך ולחברת ליסינג.
      </p>
      <label className="priority-box">
        מה חשוב לכם ברכב?
        <input
          className="field"
          value={props.priorities}
          onChange={(e) => props.onPriorities(e.target.value)}
          placeholder="למשל: 7 מושבים, צריכת דלק, בלי ליסינג, מוסך ליד הבית, תקציב עד 90 אלף"
        />
        <small>נשמר במחשב הזה בלבד, נכנס לפרומפט המועתק וגם לשיחת ה-API. עדכון מה-GitHub לא מוחק את זה.</small>
      </label>
      <div className="row" style={{ margin: "12px 0" }}>
        <button className="primary" type="button" onClick={copy}>
          {copied ? "הועתק — פתחו עכשיו LLM" : "העתק פרומפט"}
        </button>
        {TARGETS.map((t) => (
          <a
            key={t.id}
            className={`ghost ${nextChat && t.id === "chatgpt" ? "nudge-blink" : ""}`}
            href={t.url}
            target="_blank"
            rel="noreferrer"
            style={{ textDecoration: "none" }}
          >
            {t.id === "chatgpt" && nextChat ? "השלב הבא: ChatGPT" : t.name}
          </a>
        ))}
        {props.onGoChat && (
          <button
            className={`ghost ${nextChat ? "nudge-blink" : ""}`}
            type="button"
            onClick={props.onGoChat}
          >
            או שאלו כאן באפליקציה
          </button>
        )}
      </div>
      <pre className="prompt-box">{props.prompt}</pre>
    </div>
  );
}
