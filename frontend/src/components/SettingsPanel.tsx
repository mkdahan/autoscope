import { useEffect, useState } from "react";
import { fetchProviders, LlmSettings } from "../api";
import { AppError, fromUnknown } from "../errors";
import { ErrorCard } from "./ErrorCard";

export function SettingsPanel(props: {
  settings: LlmSettings;
  onChange: (s: LlmSettings) => void;
  onGoChat?: () => void;
}) {
  const [providers, setProviders] = useState<Record<string, { label: string; default_model: string }>>({});
  const [error, setError] = useState<AppError | null>(null);

  useEffect(() => {
    fetchProviders()
      .then((p) => {
        setProviders(p);
        setError(null);
      })
      .catch((err) => setError(fromUnknown(err, "טעינת ספקי LLM")));
  }, []);

  const s = props.settings;
  return (
    <>
      {error && <ErrorCard error={error} onDismiss={() => setError(null)} />}
      <div className="settings-grid">
      <p className="lede">
        המפתחות לא עולים לשרת שלנו לצמיתות — הם נשלחים רק בזמן שיחה, ונשמרים ב־localStorage
        במכשיר. לאטוסקופ אין שרת ענן משלו למפתחות.
      </p>
      <label>
        ספק
        <select
          className="field"
          value={s.provider}
          onChange={(e) => props.onChange({ ...s, provider: e.target.value })}
        >
          {Object.entries(providers).length
            ? Object.entries(providers).map(([id, p]) => (
                <option key={id} value={id}>
                  {p.label}
                </option>
              ))
            : ["openai", "anthropic", "google", "groq", "ollama"].map((id) => (
                <option key={id} value={id}>
                  {id}
                </option>
              ))}
        </select>
      </label>
      <label>
        API key
        <input
          className="field"
          type="password"
          value={s.api_key}
          onChange={(e) => props.onChange({ ...s, api_key: e.target.value })}
          placeholder="sk-... / groq-... / AIza..."
        />
      </label>
      <label>
        מודל (רשות)
        <input
          className="field"
          value={s.model}
          onChange={(e) => props.onChange({ ...s, model: e.target.value })}
          placeholder={providers[s.provider]?.default_model || ""}
        />
      </label>
      <label>
        Base URL (רשות, ל־Ollama / פרוקסי)
        <input
          className="field"
          value={s.base_url}
          onChange={(e) => props.onChange({ ...s, base_url: e.target.value })}
          placeholder="http://127.0.0.1:11434/v1"
        />
      </label>
      {props.onGoChat && (s.provider === "ollama" || s.api_key) && (
        <button className="primary" type="button" onClick={props.onGoChat}>
          השלב הבא: שאלו על הרכב בשיחה
        </button>
      )}
    </div>
    </>
  );
}
