import { useState } from "react";
import { AppError, mailtoHref } from "../errors";

export function ErrorCard(props: {
  error: AppError;
  onDismiss?: () => void;
  dismissLabel?: string;
}) {
  const err = props.error;
  const [copied, setCopied] = useState(false);

  async function copyPrompt() {
    await navigator.clipboard.writeText(err.repairPrompt);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  }

  return (
    <div className="flag alert error-card" role="alert">
      <b>קרתה שגיאה</b>
      <p style={{ margin: "6px 0 10px" }}>
        {err.title}: {err.message}
      </p>
      <p className="hint" style={{ marginTop: 0 }}>
        מקום: {err.where}
        {err.requestId ? ` · מזהה דיווח ${err.requestId}` : ""}
        {err.statusCode ? ` · HTTP ${err.statusCode}` : ""}
      </p>
      <p className="lede" style={{ marginBottom: 10 }}>
        אפשר להעתיק פרומפט ל־ChatGPT / Claude שיסביר איך לתקן, או לשלוח את הפרטים למפתח.
      </p>
      <div className="row">
        <button className="primary" type="button" onClick={copyPrompt}>
          {copied ? "פרומפט התיקון הועתק" : "העתק פרומפט תיקון ל־LLM"}
        </button>
        <a className="ghost" href="https://chatgpt.com/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          ChatGPT
        </a>
        <a className="ghost" href="https://claude.ai/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          Claude
        </a>
        <a className="ghost" href={mailtoHref(err)} style={{ textDecoration: "none" }}>
          שלח למפתח ({err.developerEmail})
        </a>
        {props.onDismiss && (
          <button className="ghost" type="button" onClick={props.onDismiss}>
            {props.dismissLabel || "סגור"}
          </button>
        )}
      </div>
      <details style={{ marginTop: 12 }}>
        <summary>פרומפט התיקון</summary>
        <pre className="prompt-box" style={{ minHeight: 120, maxHeight: 280 }}>
          {err.repairPrompt}
        </pre>
      </details>
    </div>
  );
}
