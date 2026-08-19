export const DEVELOPER_EMAIL = "mkdahan@gmail.com";

export type AppError = {
  title: string;
  message: string;
  where: string;
  requestId?: string;
  repairPrompt: string;
  developerEmail: string;
  statusCode?: number;
  raw?: string;
};

export class AppErrorException extends Error {
  readonly appError: AppError;
  constructor(appError: AppError) {
    super(appError.message);
    this.name = "AppErrorException";
    this.appError = appError;
  }
}

function fallbackRepairPrompt(err: Omit<AppError, "repairPrompt" | "developerEmail"> & { repairPrompt?: string }) {
  return `אתה מהנדס שמתקן את אפליקציית אוטוסקופ (Autoscope) — FastAPI ב-backend/app ו-React ב-frontend/src.

קרתה שגיאה לא צפויה אצל משתמש:
- כותרת: ${err.title}
- הודעה: ${err.message}
- איפה: ${err.where}
- מזהה: ${err.requestId || "אין"}
- סטטוס HTTP: ${err.statusCode ?? "לא ידוע"}
- גולמי: ${err.raw || ""}

אל תמציא. הסבר מה נשבר, מה המשתמש יכול לעשות עכשיו, ואיזה תיקון קוד או פקודה להריץ.
אם חסר API בפורט 8787 או Vite ב-5173 — ציין זאת.`;
}

export function fromUnknown(err: unknown, where = "הממשק"): AppError {
  if (err instanceof AppErrorException) return err.appError;
  if (err && typeof err === "object" && "repairPrompt" in err && "message" in err) {
    return err as AppError;
  }
  const message = err instanceof Error ? err.message : String(err ?? "שגיאה לא ידועה");
  const network =
    err instanceof TypeError ||
    /failed to fetch|networkerror|load failed|econnrefused/i.test(message);
  const base = {
    title: network ? "אין חיבור לשרת אוטוסקופ" : "שגיאה לא צפויה",
    message: network
      ? "הדפדפן לא הצליח לפנות ל־API. בדקו ש־start.ps1 רץ, שהפורט 8787 פעיל, ושאין חסימת רשת."
      : message,
    where,
    raw: message.slice(0, 1500),
  };
  return {
    ...base,
    developerEmail: DEVELOPER_EMAIL,
    repairPrompt: fallbackRepairPrompt(base),
  };
}

export async function parseHttpError(response: Response, where: string): Promise<AppError> {
  const text = await response.text();
  let body: Record<string, unknown> | null = null;
  try {
    body = JSON.parse(text) as Record<string, unknown>;
  } catch {
    body = null;
  }
  const nested =
    body && typeof body.detail === "object" && body.detail !== null
      ? (body.detail as Record<string, unknown>)
      : body;
  const source = nested && nested.error ? nested : body;
  if (source && (source.error || source.repair_prompt || source.message)) {
    const title = String(source.title || "הפעולה נכשלה");
    const message = String(source.message || source.detail || text || "שגיאה");
    const payload: AppError = {
      title,
      message,
      where: String(source.where || where),
      requestId: source.request_id ? String(source.request_id) : undefined,
      repairPrompt: String(source.repair_prompt || ""),
      developerEmail: String(source.developer_email || DEVELOPER_EMAIL),
      statusCode: response.status,
      raw: text.slice(0, 1500),
    };
    if (!payload.repairPrompt) payload.repairPrompt = fallbackRepairPrompt(payload);
    return payload;
  }
  const proxyDown =
    !text.trim() ||
    /^internal server error$/i.test(text.trim()) ||
    /econnrefused|proxy error/i.test(text);
  if (proxyDown && response.status >= 500) {
    const fallback = {
      title: "ה-API לא רץ (פורט 8787)",
      message:
        "Vite ב-5173 חי, אבל FastAPI ב-127.0.0.1:8787 כבוי או קרס. הריצו run-autoscope.bat, או בתיקיית backend: python -m uvicorn app.main:app --reload --port 8787",
      where,
      statusCode: response.status,
      raw: (text || response.statusText).slice(0, 1500),
    };
    return {
      ...fallback,
      developerEmail: DEVELOPER_EMAIL,
      repairPrompt: fallbackRepairPrompt(fallback),
    };
  }
  const fallback = {
    title: `שגיאת שרת (${response.status})`,
    message: text.slice(0, 400) || response.statusText || "אין פירוט מהשרת",
    where,
    statusCode: response.status,
    raw: text.slice(0, 1500),
  };
  return {
    ...fallback,
    developerEmail: DEVELOPER_EMAIL,
    repairPrompt: fallbackRepairPrompt(fallback),
  };
}

export function mailtoHref(err: AppError): string {
  const subject = encodeURIComponent(`[אוטוסקופ] ${err.title} ${err.requestId ? "#" + err.requestId : ""}`.trim());
  const body = encodeURIComponent(
    [
      "שלום,",
      "",
      "קרתה שגיאה באוטוסקופ:",
      `כותרת: ${err.title}`,
      `הודעה: ${err.message}`,
      `איפה: ${err.where}`,
      `מזהה: ${err.requestId || "אין"}`,
      `סטטוס: ${err.statusCode ?? "אין"}`,
      `דפדפן: ${typeof navigator !== "undefined" ? navigator.userAgent : ""}`,
      `כתובת: ${typeof location !== "undefined" ? location.href : ""}`,
      "",
      "פרומפט ל-LLM לתיקון:",
      err.repairPrompt.slice(0, 1800),
      "",
      "(אם נחתך — המשתמש יכול להעתיק את הפרומפט המלא מהמסך)",
    ].join("\n"),
  );
  return `mailto:${err.developerEmail || DEVELOPER_EMAIL}?subject=${subject}&body=${body}`;
}
