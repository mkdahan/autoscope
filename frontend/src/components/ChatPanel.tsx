import { FormEvent, useEffect, useState } from "react";
import { chatVehicle, Country, LlmSettings, VehicleReport } from "../api";
import { AppError, fromUnknown } from "../errors";
import { ErrorCard } from "./ErrorCard";

export function ChatPanel(props: {
  report: VehicleReport;
  country: Country;
  euCountry: string;
  language: string;
  settings: LlmSettings;
  notesPrefix?: string;
  priorities?: string;
  onPriorities?: (v: string) => void;
  onNeedKey?: () => void;
}) {
  const [message, setMessage] = useState("נתח את הרכב. מה לשאול את המוכר ועל מה לא לוותר?");
  const [history, setHistory] = useState<{ role: string; content: string }[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<AppError | null>(null);

  useEffect(() => {
    setHistory([]);
  }, [props.report.normalized]);

  const needsKey = props.settings.provider !== "ollama" && !props.settings.api_key;

  async function send(e: FormEvent) {
    e.preventDefault();
    if (needsKey) {
      props.onNeedKey?.();
      return;
    }
    setError(null);
    setBusy(true);
    const payload = props.notesPrefix
      ? `${props.notesPrefix}\n\n${message}`
      : message;
    const next = [...history, { role: "user", content: message }];
    setHistory(next);
    try {
      const res = await chatVehicle({
        query: props.report.query,
        country: props.country,
        eu_country: props.euCountry,
        language: props.language,
        message: payload,
        history,
        settings: props.settings,
      });
      setHistory([...next, { role: "assistant", content: res.reply }]);
      setMessage("");
    } catch (err) {
      setError(fromUnknown(err, "שיחת LLM"));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <p className="lede">
        מחובר לספק שהגדרתם. המפתח נשמר רק בדפדפן זה. בלי מפתח — השתמשו בלשונית הפרומפט
        והדביקו באתר חינמי.
      </p>
      {props.onPriorities && (
        <label className="priority-box">
          מה חשוב לכם ברכב?
          <input
            className="field"
            value={props.priorities || ""}
            onChange={(e) => props.onPriorities?.(e.target.value)}
            placeholder="למשל: אמינות, 7 מושבים, בלי ליסינג"
          />
        </label>
      )}
      <div className="chat-log">
        {history.length === 0 && <div className="hint">עדיין אין שיחה על הלוחית הזו.</div>}
        {history.map((m, i) => (
          <div key={i} className={`msg ${m.role}`}>
            <b>{m.role === "user" ? "אתם" : "אוטוסקופ"}</b>
            <div style={{ whiteSpace: "pre-wrap" }}>{m.content}</div>
          </div>
        ))}
      </div>
      <form className="row" onSubmit={send} style={{ marginTop: 10 }}>
        <input value={message} onChange={(e) => setMessage(e.target.value)} disabled={needsKey} />
        {needsKey ? (
          <button className="primary nudge-blink" type="button" onClick={() => props.onNeedKey?.()}>
            השלב הבא: הזינו מפתח בהגדרות
          </button>
        ) : (
          <button className="primary" disabled={busy}>
            {busy ? "חושב…" : "שאל"}
          </button>
        )}
      </form>
      {error && (
        <div style={{ marginTop: 12 }}>
          <ErrorCard error={error} onDismiss={() => setError(null)} />
        </div>
      )}
    </div>
  );
}
