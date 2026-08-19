export type BuyerNotes = {
  leviPrice: string;
  askingPrice: string;
  listingUrl: string;
  extra: string;
};

export function emptyNotes(): BuyerNotes {
  return { leviPrice: "", askingPrice: "", listingUrl: "", extra: "" };
}

export function enrichPrompt(base: string, notes: BuyerNotes, priorities = ""): string {
  const lines: string[] = [];
  if (priorities.trim()) {
    lines.push(`- מה חשוב לקונה ברכב (חובה להתייחס במפורש): ${priorities.trim()}`);
  }
  if (notes.leviPrice.trim()) {
    lines.push(
      `- מחיר לוי יצחק (הוזן ידנית מהאפליקציה הרשמית, לא נשאב אוטומטית): ${notes.leviPrice.trim()}`,
    );
  }
  if (notes.askingPrice.trim()) {
    lines.push(`- מחיר מבוקש במודעה: ${notes.askingPrice.trim()}`);
  }
  if (notes.listingUrl.trim()) {
    lines.push(`- קישור למודעה: ${notes.listingUrl.trim()}`);
  }
  if (notes.extra.trim()) {
    lines.push(`- הערות הקונה: ${notes.extra.trim()}`);
  }
  if (!lines.length) return base;
  return `${base}

## נתונים שהקונה הזין ידנית
${lines.join("\n")}
התייחס למחיר לוי יצחק רק אם הוזן. אל תמציא מחירון אם השדה ריק.
אם צוין מה חשוב לקונה — התאם את השאלות, את בדיקת המוסך ואת משא ומתן המחיר לזה.
`;
}
