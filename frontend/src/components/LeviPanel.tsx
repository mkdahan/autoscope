import { BuyerNotes } from "../notes";

export function LeviPanel(props: {
  notes: BuyerNotes;
  onChange: (n: BuyerNotes) => void;
}) {
  const n = props.notes;
  return (
    <div className="panel" style={{ marginBottom: 16 }}>
      <h3 style={{ marginTop: 0, fontFamily: '"Frank Ruhl Libre", serif' }}>מחירון ומודעה</h3>
      <p className="lede">
        ללוי יצחק <b>אין מסד טבלה ציבורי</b> ואין API. האפליקציה שלהם חוסמת הטמעה (iframe),
        ושאיבה מ־sandbox תהיה גרידה של מוצר קנייני. הדרך החוקית: לפתוח את האפליקציה הרשמית,
        להעתיק את המחיר, ולהדביק כאן — ואז זה נכנס לפרומפט. חלופות טבלאיות אמיתיות:
        מחירון היבואן ב־data.gov.il (נשלף אוטומטית), שיערוך פחת גס, מחירון העם של משרד התחבורה,
        וחיפוש יד2 לדגם. רשות הדואר לא מפרסמת מחירון רכב.
      </p>
      <div className="row" style={{ margin: "10px 0" }}>
        <a className="ghost" href="https://play.google.com/store/apps/details?id=com.levinew.app" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          אפליקציית לוי יצחק
        </a>
        <a className="ghost" href="https://carlistprice.mot.gov.il/" target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
          מחירון העם (משרד התחבורה)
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
    </div>
  );
}
