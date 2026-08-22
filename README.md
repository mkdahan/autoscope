# אוטוסקופ (Autoscope)

אפליקציית איסוף מידע על רכב לפי **לוחית רישוי / VIN**.  
סמל המותג: עדשת-זכוכית מגדלת עם רכב במרכז (קובץ `branding/autoscope-icon.png`).

הממשק בעברית (RTL), מוכן ל־PWA ולאריזת **Android APK** דרך Capacitor.

## מה האוסף באמת (ומה לא)

| מקור | סוג | בתוך האפליקציה? |
|---|---|---|
| [data.gov.il](https://data.gov.il) — רישום פרטי/מסחרי, מוניות, יבוא אישי, ביטול, ריקול, בעלות, ק״מ/שינוי מבנה, תג נכה, WLTP | API ממשלתי פתוח | כן, חי |
| NHTSA vPIC + recalls/complaints | API אמריקאי פתוח לפי VIN/דגם | כן, חי |
| RDW הולנד | API אירופי פתוח לפי לוחית | כן, חי (מדינה NL) |
| Wayback Machine | הופעות ישנות של דף הדוח | ניסיון חי |
| [Carzone](https://www.carzone.co.il/) / [check-car](https://www.check-car.co.il/) / [Computest](https://www.computest.co.il/) | דוחות בתשלום | קישור ישיר לפי לוחית, בלי גרידה |
| [יד2](https://www.yad2.co.il/) / [Carwiz](https://carwiz.co.il/) / [משומשת](https://meshumeshet.com/) | לוחות מודעות | קישור חיפוש לפי יצרן-דגם-שנה |
| [מחירון לוי יצחק](https://levi-itzhak.co.il/) | מחירון קנייני | **אין API ציבורי**. נפתח קישור לאפליקציה הרשמית בלבד |
| הלמ״ס תאונות דרכים | סטטיסטיקה לפי אזור | **אין לוחית**. פרטיות. מופיע כמגבלת דוח |

אין מאגר תאונות חינמי בישראל שמחזיר «הלוחית הזו הייתה בתאונה». מי שמוכר לכם את זה כמובטח — מוכר ניחוש או דאטה לא-ציבורי.

## הרצה בכל מחשב Windows

לחיצה כפולה על **`run-autoscope.bat`** (או `הפעל-אוטוסקופ.bat`).

בפעם הראשונה הסקריפט:

1. מתקין **Python 3.10+** אם חסר (winget, ואם אין — מתקין שקט מ־python.org).
2. מתקין **Node.js LTS** אם חסר (winget, ואם אין — גרסה ניידת בלי הרשאות מנהל).
3. מתקין את חבילות הפרויקט (`pip` + `npm`).
4. מפעיל את ה-API על פורט **8787**, ממתין ל־`/api/health`, מפעיל את הממשק על **5173**, ורק אז פותח את הדפדפן. אם ה-API נופל — החלון `Autoscope API` מנסה להעלות אותו שוב לבד.

אם ההפעלה נכשלת יוצג פרומפט תיקון ל־LLM, עם אפשרות לשלוח ל־mkdahan@gmail.com.

עצירה: סגירת החלונות `Autoscope API` ו־`Autoscope UI`.

### הרצה ידנית (למפתחים שכבר מותקנים אצלם Python/Node)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8787
```

בטרמינל שני:

```powershell
cd frontend
npm install
npm run dev
```

פתחו http://localhost:5173 — חיפוש לדוגמה: `251-45-901` (שברולט Traverse 2018 מהקישורים שסיפקתם).

מיד מתחת לחיפוש מופיע **תקציר לקונה**: מה נמצא, מה חסר, ציון סיכון, קישור למגזין אוטו לפי דגם+שנה, וחיפוש מוכן ב**קארספורום**. שדות חסרים בטבלה נפתחים בחלון קבוע (אפשר להזיז אליו את העכבר) עם הסבר איפה להשיג את הנתון.

כפתורי **עדכון** / **ריסטארט** בראש המסך: Git נמשך מ־GitHub, והחיפוש האחרון נפתח מחדש. מפתחות LLM והשדה «מה חשוב לכם ברכב» נשמרים ב־localStorage ולא נמחקים בעדכון.


## פרומפט LLM

אחרי חיפוש: לשונית **פרומפט LLM** → העתק → הדבקה ב־ChatGPT / Claude / Gemini / Perplexity / DeepSeek / Qwen.

לשונית **שיחה עם API** עובדת אחרי שמזינים מפתח בהגדרות (OpenAI, Anthropic, Gemini, Groq, Mistral, OpenRouter, DeepSeek, או Ollama מקומי). המפתח נשמר ב־localStorage במכשיר בלבד.

## Android APK

```powershell
cd frontend
npm run build
npx cap add android
npx cap sync android
npx cap open android
```

ב־Android Studio: Build → Build APK / App Bundle.  
`appId`: `il.autoscope.app`. החליפו את האייקון ב־`frontend/android/app/src/main/res/` ב־`branding/autoscope-icon.png`.

לחיבור לשרת מהטלפון, עדכנו ב־`frontend/capacitor.config.ts` את `server.url` לכתובת ה־API ברשת המקומית, או אספו את ה־frontend לתוך FastAPI (`frontend/dist`) והריצו את הבקאנד כשרת יחיד.

## בינלאומי

- **ישראל**: לוחית 7–8 ספרות.
- **ארה״ב**: VIN 17 תווים (NHTSA). לוחית היא ברמת מדינה — אין API פדרלי חינמי.
- **אירופה**: הולנד (RDW) חיה; שאר המדינות — קישור לפורטל הממשלתי + AutoScout/Mobile.de.
- **סין**: אין API ציבורי לפי לוחית; קישור ל־交管12123 ולקטלוג MIIT.

## אזהרה משפטית

האפליקציה משתמשת במאגרי מידע פתוחים ובקישורים. אין לגרוד אתרי דוחות בתשלום או את אפליקציית לוי יצחק. הנתונים עלולים להיות חסרים או לא מעודכנים; זו עזרה לקונה, לא חוות דעת שמאי.
