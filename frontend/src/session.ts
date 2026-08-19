import { BuyerNotes, emptyNotes } from "./notes";

const SESSION_KEY = "autoscope.session";
const NOTES_KEY = "autoscope.notes";
const PRIORITIES_KEY = "autoscope.priorities";

export type SessionState = {
  query: string;
  country: string;
  euCountry: string;
  language: string;
  autoGo?: boolean;
};

export function loadSession(): SessionState {
  try {
    return {
      query: "251-45-901",
      country: "IL",
      euCountry: "NL",
      language: "he",
      autoGo: false,
      ...JSON.parse(localStorage.getItem(SESSION_KEY) || "{}"),
    };
  } catch {
    return { query: "251-45-901", country: "IL", euCountry: "NL", language: "he" };
  }
}

export function saveSession(s: SessionState) {
  const prev = loadSession();
  localStorage.setItem(SESSION_KEY, JSON.stringify({ ...prev, ...s }));
}

export function loadNotes(): BuyerNotes {
  try {
    return { ...emptyNotes(), ...JSON.parse(localStorage.getItem(NOTES_KEY) || "{}") };
  } catch {
    return emptyNotes();
  }
}

export function saveNotes(n: BuyerNotes) {
  localStorage.setItem(NOTES_KEY, JSON.stringify(n));
}

export function loadPriorities(): string {
  try {
    return localStorage.getItem(PRIORITIES_KEY) || "";
  } catch {
    return "";
  }
}

export function savePriorities(text: string) {
  localStorage.setItem(PRIORITIES_KEY, text);
}
