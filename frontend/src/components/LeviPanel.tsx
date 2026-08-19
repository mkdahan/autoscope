import { BuyerNotes } from "../notes";

export function LeviPanel(props: {
  notes: BuyerNotes;
  onChange: (n: BuyerNotes) => void;
  onAskLlm?: () => void;
}) {
  const n = props.notes;
  return (
    <div className="panel" style={{ marginBottom: 16 }}>
      <h3 style={{ marginTop: 0, fontFamily: '"Frank Ruhl Libre", serif' }}>מחירון ומודעה</h3>
      <p className="lede">
        מחירון לוי יצחק <b>אי אפשר לשלוף</b>: אין API, אין קובץ טבלה ציבורי, והאפליקציה לא רצה בדפדפן
        (גם לא ב־iframe וגם לא ב־VM של אנדרואיד בתוך אוטוסקופ — זה כבד וגרידה אסורה).
        היא רשמית בטלפון: אנדרואיד, אייפון, ובמק עם שבב Apple. פתחו, בדקו לפי לוחית, והדביקו כאן.
        חלופות פתוחות: מחירון העם, חיפוש יד2 לדגם, ומחירון יבואן אם הוא במאגר הממשלתי.
      </p>
      <div className="row" style={{ margin: "10px 0" }}>
        <a className="ghost" href="https://levi-itzhak.co.il/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          לוי יצחק — אתר
        </a>
        <a className="ghost" href="https://play.google.com/store/apps/details?id=com.levinew.app" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          Google Play
        </a>
        <a className="ghost" href="https://apps.apple.com/il/app/id1478184705" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          App Store / מק
        </a>
        <a className="ghost" href="https://carlistprice.mot.gov.il/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          מחירון העם
        </a>
        <a className="ghost" href="https://cardna.co.il/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          CarDNA — שותף רשמי
        </a>
      </div>
      <div className="settings-grid">
        <label>
          מחיר לוי יצחק (הדבקה ידנית)
          <input
            className="field"
            value={n.leviPrice}
            onChange={(e) => props.onChange({ ...n, leviPrice: e.target.value })}
            placeholder="למשל 92,000 ₪ / טווח 88–96 אלף"
          />
        </label>
        <label>
          מחיר מבוקש במודעה
          <input
            className="field"
            value={n.askingPrice}
            onChange={(e) => props.onChange({ ...n, askingPrice: e.target.value })}
            placeholder="למשל 79,000 ₪"
          />
        </label>
        <label>
          קישור למודעה (יד2 / משומשת / Carwiz)
          <input
            className="field"
            value={n.listingUrl}
            onChange={(e) => props.onChange({ ...n, listingUrl: e.target.value })}
            placeholder="https://www.yad2.co.il/vehicles/item/..."
          />
        </label>
        <label>
          הערות ל־LLM (ק״מ שהמוכר אמר, ליסינג, תאונה…)
          <input
            className="field"
            value={n.extra}
            onChange={(e) => props.onChange({ ...n, extra: e.target.value })}
            placeholder="המוכר טוען 140 אלף ק״מ, ליסינג פרטי שנתיים"
          />
        </label>
      </div>
      {props.onAskLlm && (
        <div className="row" style={{ marginTop: 12 }}>
          <button className="primary" type="button" onClick={props.onAskLlm}>
            השלב הבא: הכניסו את המחיר לפרומפט LLM
          </button>
        </div>
      )}
    </div>
  );
}
