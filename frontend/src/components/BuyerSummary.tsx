import { BuyerSummary as Summary, VehicleImage } from "../api";
import { ActionText } from "./ActionText";

export function BuyerSummaryCard(props: {
  summary: Summary;
  image?: VehicleImage | null;
  onAskLlm?: () => void;
  askLlmNudge?: boolean;
}) {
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
          <p className="eyebrow">תקציר קנייתי — הרכב שחיפשתם</p>
          <h3>{s.headline}</h3>
          {s.blurb && (
            <p className="buyer-blurb">
              <ActionText text={s.blurb} />
            </p>
          )}
          <div className="risk-row">
            <div className={`risk-chip score-${s.risk_score >= 65 ? "hi" : s.risk_score >= 40 ? "mid" : "lo"}`}>
              ציון סיכון {s.risk_score}/100
            </div>
            <span className={s.risk_score >= 40 ? "hl-action" : undefined}>{s.risk_label}</span>
            {s.test_days != null && (
              <span className="badge">
                {s.test_days >= 0 ? (
                  `${s.test_days} ימים לטסט`
                ) : (
                  <strong className="hl-action">הטסט פג לפני {Math.abs(s.test_days)} ימים</strong>
                )}
              </span>
            )}
          </div>
          {props.onAskLlm && (
            <div className="row" style={{ marginTop: 12 }}>
              <button
                className={`primary llm-cta ${props.askLlmNudge ? "nudge-blink" : ""}`}
                type="button"
                onClick={props.onAskLlm}
              >
                שאלו את ה-LLM על הרכב הזה
              </button>
            </div>
          )}
        </div>
      </div>
      {(s.price_story || s.insurance_story) && (
        <div className="found-missing money-box">
          {s.price_story && (
            <div>
              <h4>{s.price_title || "מחירון לוי יצחק — אי אפשר לשלוף אוטומטית"}</h4>
              <p className="buyer-blurb">
                <ActionText text={s.price_story} />
              </p>
              <div className="row">
                {s.levi_site_url && (
                  <a className="ghost" href={s.levi_site_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                    לוי יצחק — אתר
                  </a>
                )}
                {s.levi_play_url && (
                  <a className="ghost" href={s.levi_play_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                    Google Play
                  </a>
                )}
                {s.levi_ios_url && (
                  <a className="ghost" href={s.levi_ios_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                    App Store / מק
                  </a>
                )}
                {s.mot_price_url && (
                  <a className="ghost" href={s.mot_price_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                    מחירון העם
                  </a>
                )}
                {s.yad2_url && (
                  <a className="ghost" href={s.yad2_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                    חיפוש יד2 לדגם
                  </a>
                )}
              </div>
            </div>
          )}
          {s.insurance_story && (
            <div>
              <h4>ביטוח — שיערוך גס, לא הצעה</h4>
              <p className="buyer-blurb">
                <ActionText text={s.insurance_story} />
              </p>
              <div className="row">
                {s.insurance_url && (
                  <a className="ghost" href={s.insurance_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                    השוואה בוובי
                  </a>
                )}
                <a className="ghost" href="https://10b.co.il/compulsory/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                  10 ביטוח
                </a>
              </div>
            </div>
          )}
        </div>
      )}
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
            <p>
              {mag.fetched ? (
                <ActionText text={mag.summary} />
              ) : (
                <ActionText text="לא הצלחנו למשוך את חוות הדעת אוטומטית (ייתכן שהדגם בעברית בלי slug, או שהעמוד חסום). פתחו את הקישור לפי שנה." />
              )}
            </p>
            {mag.known_issues.length > 0 && (
              <ul>
                {mag.known_issues.map((iss) => (
                  <li key={iss.slice(0, 40)}>
                    <ActionText text={iss} />
                  </li>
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
              <li key={idea}>
                <ActionText text={idea} />
              </li>
            ))}
          </ol>
        </div>
      )}
    </section>
  );
}
