import { BuyerSummary as Summary, VehicleImage } from "../api";

export function BuyerSummaryCard(props: { summary: Summary; image?: VehicleImage | null }) {
  const s = props.summary;
  const mag = s.magazine;
  return (
    <section className="buyer-summary">
      <div className="buyer-summary-main">
        {props.image && (
          <img
            className="car-photo"
            src={props.image.url}
            alt={props.image.credit || "תמונת דגם"}
            title={
              props.image.matched_color
                ? `ויקיפדיה · ניסיון התאמת צבע · ${props.image.credit}`
                : `ויקיפדיה · ${props.image.credit} (לא לפי הצבע הרשום)`
            }
          />
        )}
        <div>
          <p className="eyebrow">תקציר לקונה — מיד אחרי החיפוש</p>
          <h3>{s.headline}</h3>
          <div className="risk-row">
            <div className={`risk-chip score-${s.risk_score >= 65 ? "hi" : s.risk_score >= 40 ? "mid" : "lo"}`}>
              ציון סיכון {s.risk_score}/100
            </div>
            <span>{s.risk_label}</span>
            {s.test_days != null && (
              <span className="badge">
                {s.test_days >= 0 ? `${s.test_days} ימים לטסט` : `הטסט פג לפני ${Math.abs(s.test_days)} ימים`}
              </span>
            )}
          </div>
        </div>
      </div>
      <div className="found-missing">
        <div>
          <h4>מה מצאנו וחשוב לדעת</h4>
          <ul>
            {s.found.length ? s.found.map((x) => <li key={x}>{x}</li>) : <li>מעט מאוד מהמאגרים הפתוחים</li>}
          </ul>
        </div>
        <div>
          <h4>מה לא הצלחנו לשלוף</h4>
          <ul className="missing-list">
            {s.missing.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
          <p className="hint">עמדו עם העכבר על שדה חסר בטבלת הפרמטרים — החלון נשאר פתוח כשעוברים אליו, עם קישורים איפה להשיג את הנתון.</p>
        </div>
      </div>
      {mag && (
        <div className={`magazine ${mag.fetched ? "got" : ""}`}>
          <div>
            <b>{mag.fetched ? "מגזין אוטו — נשלף תקציר לדגם" : "מגזין אוטו — קישור לדגם"}</b>
            <p>{mag.fetched ? mag.summary : "לא הצלחנו למשוך את חוות הדעת אוטומטית (ייתכן שהדגם בעברית בלי slug, או שהעמוד חסום). פתחו את הקישור לפי שנה."}</p>
            {mag.known_issues.length > 0 && (
              <ul>
                {mag.known_issues.map((iss) => (
                  <li key={iss.slice(0, 40)}>{iss}</li>
                ))}
              </ul>
            )}
          </div>
          <div className="row">
            <a className="primary" href={mag.year_url || mag.url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
              פתחו באוטו
            </a>
            {s.forum_url && (
              <a className="ghost" href={s.forum_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                {s.forum_name} — חיפוש מוכן
              </a>
            )}
          </div>
        </div>
      )}
      {s.ideas.length > 0 && (
        <div className="forum-ideas">
          <h4>מפורומים (קארספורום / תפוז) — כדאי לזכור ברכב הזה</h4>
          <ol>
            {s.ideas.map((idea) => (
              <li key={idea}>{idea}</li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}
