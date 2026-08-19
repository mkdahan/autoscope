import { useState } from "react";
import { BuyerField, VehicleReport } from "../api";
import { LABELS } from "../labels";
import { ActionText } from "./ActionText";
import { HoverTip } from "./HoverTip";

function val(v: string | null | undefined, found: boolean) {
  if (!found || v == null || v === "") return "לא נמצא";
  return v;
}

function Spec({ field }: { field: BuyerField }) {
  return (
    <HoverTip missing={!field.found} guide={field.guide}>
      <div className={`kv ${field.found ? "" : "is-missing"}`}>
        <span>{LABELS[field.key] || field.label}</span>
        <strong className={!field.found ? "hl-action" : undefined}>{val(field.value, field.found)}</strong>
      </div>
    </HoverTip>
  );
}

export function ReportView({ report }: { report: VehicleReport }) {
  const [showDry, setShowDry] = useState(false);
  const keyFields = (report.buyer_fields || []).filter((f) => f.group === "key");
  const dryFields = (report.buyer_fields || []).filter((f) => f.group === "dry");
  const similar = report.similar_cars || [];

  return (
    <div className="report-layout">
      <div>
        <div style={{ display: "flex", gap: 12, alignItems: "center", marginBottom: 16 }}>
          <span className="plate">{report.normalized}</span>
          <span className="badge">{report.country}</span>
          <span className="badge">{report.registry_source || "ללא רישום"}</span>
        </div>

        {report.flags.length > 0 && (
          <div className="flags">
            {report.flags.map((f) => (
              <div key={f.title} className={`flag ${f.level}`}>
                <b>{f.title}</b>
                <ActionText text={f.detail} action={f.action} />
              </div>
            ))}
          </div>
        )}

        {report.stats && (report.stats.model_count != null || report.stats.public_model_count != null) && (
          <div className="grid-2" style={{ marginBottom: 18 }}>
            <div className="kv">
              <span>כמה כאלה על הכביש (דגם)</span>
              <strong>{report.stats.model_count ?? "—"}</strong>
            </div>
            <div className="kv">
              <span>אותו דגם + שנת ייצור</span>
              <strong>{report.stats.model_year_count ?? "—"}</strong>
            </div>
            <div className="kv">
              <span>מוניות / הסעות מאותו דגם</span>
              <strong>{report.stats.public_model_count ?? "—"}</strong>
            </div>
          </div>
        )}

        {report.stats?.ownership_summary?.timeline && report.stats.ownership_summary.timeline.length > 0 && (
          <div style={{ marginBottom: 18 }}>
            <h3>בעלויות קודמות (סוג בלבד — בלי שם חברה)</h3>
            <div className="sources">
              {report.stats.ownership_summary.timeline.map((row, i) => (
                <div className="source" key={`${row.from}-${i}`}>
                  <div>
                    <b>{String(row.type || "לא ידוע")}</b>
                    <small>מתאריך {String(row.from || "—")} (YYYYMM)</small>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        <h3>מה שקונים בודקים קודם (כמו ביד2)</h3>
        <div className="grid-2" style={{ marginBottom: 12 }}>
          {keyFields.map((f) => (
            <Spec key={f.key} field={f} />
          ))}
        </div>
        <button className="ghost" type="button" onClick={() => setShowDry((v) => !v)}>
          {showDry ? "הסתירו פרמטרים יבשים" : "פתחו את כל הפרמטרים היבשים"}
        </button>
        {showDry && (
          <div className="grid-2" style={{ margin: "12px 0 18px" }}>
            {dryFields.map((f) => (
              <Spec key={f.key} field={f} />
            ))}
          </div>
        )}

        <h3>מאגרים שנבדקו</h3>
        <div className="sources" style={{ marginBottom: 18 }}>
          {report.datasets.map((d) => (
            <div className="source" key={d.dataset}>
              <div>
                <b>{d.label}</b>
                <small>
                  {d.error ? `שגיאה: ${d.error}` : d.records.length ? `${d.records.length} רשומות` : "אין רשומות"}
                </small>
              </div>
              <span className={`badge ${d.records.length ? "live" : ""}`}>
                {d.records.length ? "נמצא" : "ריק"}
              </span>
            </div>
          ))}
        </div>

        <h3>מקורות להמשך בדיקה</h3>
        <div className="sources">
          {report.sources.map((s) => (
            <a className="source" key={s.id} href={s.url} target="_blank" rel="noreferrer">
              <div>
                <b>{s.name}</b>
                <small>{s.notes || s.category}</small>
              </div>
              <span className={`badge ${s.status}`}>{s.status}</span>
            </a>
          ))}
        </div>

        <h3 style={{ marginTop: 22 }}>מה אי אפשר לדעת מכאן</h3>
        <ul className="limitations">
          {report.limitations.map((l) => (
            <li key={l}>
              <ActionText text={l} />
            </li>
          ))}
        </ul>
      </div>

      <aside className="similar-side">
        <h3>באותה קטגוריה ובשנתון</h3>
        <p className="hint">דגמים אחרים מאותו סוג דגם במאגר הרישוי, בלי לוחיות של אנשים אחרים. לחיצה פותחת את מגזין אוטו.</p>
        {similar.length === 0 && <p className="hint">אין מספיק נתוני קטגוריה להשוואה.</p>}
        {similar.map((c) => {
          const body = (
            <>
              <div>
                <b>
                  {c.make} {c.model}
                </b>
                <small>
                  {c.year ?? ""} {c.fuel ? `· ${c.fuel}` : ""} {c.category ? `· ${c.category}` : ""}
                </small>
              </div>
              {c.magazine_url && <span className="badge live">מגזין אוטו</span>}
            </>
          );
          return c.magazine_url ? (
            <a
              className="source similar-mag"
              key={`${c.make}-${c.model}`}
              href={c.magazine_url}
              target="_blank"
              rel="noreferrer"
              title="פתחו במגזין אוטו"
            >
              {body}
            </a>
          ) : (
            <div className="source" key={`${c.make}-${c.model}`}>
              {body}
            </div>
          );
        })}
      </aside>
    </div>
  );
}
