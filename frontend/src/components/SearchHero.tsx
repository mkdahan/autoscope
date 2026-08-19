import { FormEvent, useMemo } from "react";
import { Country, lookupVehicle, VehicleImage, VehicleReport } from "../api";
import { AppError, fromUnknown } from "../errors";

const EXAMPLES = ["251-45-901", "1GNER8KW7JJ155966", "AB123C"];

export function SearchHero(props: {
  query: string;
  country: Country;
  euCountry: string;
  language: string;
  loading: boolean;
  image?: VehicleImage | null;
  onQuery: (v: string) => void;
  onCountry: (v: Country) => void;
  onEu: (v: string) => void;
  onLang: (v: string) => void;
  onResult: (r: VehicleReport) => void;
  onError: (e: AppError | null) => void;
  onLoading: (v: boolean) => void;
}) {
  async function submit(e: FormEvent) {
    e.preventDefault();
    props.onError(null);
    props.onLoading(true);
    try {
      const report = await lookupVehicle({
        query: props.query,
        country: props.country,
        eu_country: props.euCountry,
        language: props.language,
      });
      props.onResult(report);
    } catch (err) {
      props.onError(fromUnknown(err, "חיפוש רכב"));
    } finally {
      props.onLoading(false);
    }
  }

  return (
    <section className="hero">
      <div>
        <h2>לוחית אחת. כל המקורות. פרומפט מוכן ל־LLM.</h2>
        <p className="lede">
          אוטוסקופ אוסף מאגרי משרד התחבורה, קריאות תיקון, בעלות, קילומטראז׳, NHTSA
          לדגמי ארה״ב, וקישורים ליד2 / Carzone / משומשת — ואז בונה לכם טקסט להדבקה
          ב־ChatGPT, Claude או Gemini, או שיחה מתוך האפליקציה עם מפתח API.
        </p>
      </div>
      <form className="search-card" onSubmit={submit}>
        {props.image && (
          <img className="search-photo" src={props.image.url} alt={props.image.credit || "דגם"} />
        )}
        <div className="row">
          <input
            value={props.query}
            onChange={(e) => props.onQuery(e.target.value)}
            placeholder="לוחית רישוי או VIN"
            autoFocus
          />
          <select
            value={props.country}
            onChange={(e) => props.onCountry(e.target.value as Country)}
          >
            <option value="AUTO">זיהוי אוטומטי</option>
            <option value="IL">ישראל</option>
            <option value="US">ארה״ב (VIN)</option>
            <option value="EU">אירופה</option>
            <option value="CN">סין</option>
          </select>
        </div>
        {props.country === "EU" && (
          <div className="row" style={{ marginTop: 8 }}>
            <select value={props.euCountry} onChange={(e) => props.onEu(e.target.value)}>
              {["NL", "GB", "DE", "FR", "IT", "ES", "PL", "SE", "NO", "FI"].map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </div>
        )}
        <div className="row" style={{ marginTop: 8 }}>
          <select value={props.language} onChange={(e) => props.onLang(e.target.value)}>
            <option value="he">פרומפט בעברית</option>
            <option value="en">Prompt in English</option>
            <option value="zh">中文提示词</option>
          </select>
          <button className="primary" disabled={props.loading || props.query.trim().length < 3}>
            {props.loading ? "אוסף מקורות…" : "חקור רכב"}
          </button>
        </div>
        <p className="hint">
          דוגמאות: {EXAMPLES.join(" · ")} · בישראל 7–8 ספרות, בארה״ב VIN בן 17 תווים.
        </p>
      </form>
    </section>
  );
}

export function useHeadline(report: VehicleReport | null) {
  return useMemo(() => {
    const v = report?.vehicle;
    if (!v) return null;
    return [v.tozeret_nm, v.kinuy_mishari, v.shnat_yitzur, v.Make, v.Model, v.ModelYear]
      .filter(Boolean)
      .join(" ");
  }, [report]);
}
