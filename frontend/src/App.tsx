import { useEffect, useMemo, useState } from "react";
import { Country, loadSettings, saveSettings, lookupVehicle, VehicleReport } from "./api";
import { BuyerSummaryCard } from "./components/BuyerSummary";
import { ChatPanel } from "./components/ChatPanel";
import { ErrorCard } from "./components/ErrorCard";
import { LeviPanel } from "./components/LeviPanel";
import { PromptPanel } from "./components/PromptPanel";
import { ReportView } from "./components/ReportView";
import { SearchHero, useHeadline } from "./components/SearchHero";
import { SettingsPanel } from "./components/SettingsPanel";
import { UpdateBar } from "./components/UpdateBar";
import { AppError, fromUnknown } from "./errors";
import { enrichPrompt } from "./notes";
import {
  loadNotes,
  loadPriorities,
  loadSession,
  saveNotes,
  savePriorities,
  saveSession,
} from "./session";

type Tab = "report" | "prompt" | "chat" | "settings";

export default function App() {
  const boot = loadSession();
  const [tab, setTab] = useState<Tab>("report");
  const [query, setQuery] = useState(boot.query);
  const [country, setCountry] = useState<Country>((boot.country as Country) || "IL");
  const [euCountry, setEuCountry] = useState(boot.euCountry);
  const [language, setLanguage] = useState(boot.language);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<AppError | null>(null);
  const [report, setReport] = useState<VehicleReport | null>(null);
  const [settings, setSettings] = useState(loadSettings());
  const [notes, setNotes] = useState(loadNotes());
  const [priorities, setPriorities] = useState(loadPriorities());
  const [promptNudge, setPromptNudge] = useState(false);
  const headline = useHeadline(report);
  const fullPrompt = useMemo(
    () => (report ? enrichPrompt(report.prompt, notes, priorities) : ""),
    [report, notes, priorities],
  );
  const session = { query, country, euCountry, language };

  useEffect(() => {
    saveSettings(settings);
  }, [settings]);
  useEffect(() => {
    saveNotes(notes);
  }, [notes]);
  useEffect(() => {
    savePriorities(priorities);
  }, [priorities]);
  useEffect(() => {
    saveSession(session);
  }, [query, country, euCountry, language]);

  function goTab(id: Tab) {
    setTab(id);
    if (id === "prompt" || id === "chat") setPromptNudge(false);
    window.setTimeout(() => {
      const el =
        (id === "prompt" && document.getElementById("prompt-panel")) ||
        document.getElementById("workspace");
      el?.scrollIntoView({ behavior: "smooth", block: "start" });
    }, 40);
  }

  function finishSearch(r: VehicleReport) {
    setReport(r);
    setTab("report");
    setPromptNudge(true);
    window.setTimeout(() => {
      document.querySelector(".llm-cta")?.scrollIntoView({ behavior: "smooth", block: "center" });
    }, 160);
  }

  async function runSearch(nextQuery = query, auto = false) {
    setError(null);
    setPromptNudge(false);
    setLoading(true);
    document.getElementById("search-card")?.scrollIntoView({ behavior: "smooth", block: "center" });
    try {
      const r = await lookupVehicle({
        query: nextQuery,
        country,
        eu_country: euCountry,
        language,
      });
      finishSearch(r);
      if (auto) saveSession({ ...session, query: nextQuery, autoGo: false });
    } catch (err) {
      setError(fromUnknown(err, "חיפוש רכב"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const q = params.get("q") || (boot.autoGo ? boot.query : "");
    const go = params.get("go") === "1" || boot.autoGo;
    if (q && go) {
      setQuery(q);
      void runSearch(q, true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className={`app-shell ${loading ? "is-searching-app" : ""}`}>
      {loading && (
        <div className="search-toast" role="status" aria-live="assertive">
          <span className="search-spinner" aria-hidden />
          <div>
            <b>מתבצע חיפוש — המתינו בסבלנות</b>
            <span>מאגרי משרד התחבורה לפעמים איטיים. אל תרעננו ואל תלחצו שוב.</span>
          </div>
        </div>
      )}
      <header className="topbar">
        <a className="brand" href="/">
          <img src="/autoscope-icon.png" alt="סמל אוטוסקופ" />
          <div>
            <h1>אוטוסקופ</h1>
            <p>Autoscope · בדיקת רכב לפי לוחית</p>
          </div>
        </a>
        <div className="top-actions">
          <UpdateBar session={session} hasReport={!!report} />
          <nav className="nav">
            {(
              [
                ["report", "דוח"],
                ["prompt", promptNudge && !loading ? "שאלו את ה-LLM" : "פרומפט LLM"],
                ["chat", "שיחה עם API"],
                ["settings", "הגדרות"],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                className={`${tab === id ? "active" : ""} ${id === "prompt" && promptNudge && !loading ? "nudge-blink" : ""}`}
                onClick={() => goTab(id)}
              >
                {label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <SearchHero
        query={query}
        country={country}
        euCountry={euCountry}
        language={language}
        loading={loading}
        image={report?.image}
        onQuery={setQuery}
        onCountry={setCountry}
        onEu={setEuCountry}
        onLang={setLanguage}
        onResult={finishSearch}
        onError={setError}
        onLoading={(v) => {
          setLoading(v);
          if (v) setPromptNudge(false);
        }}
      />

      {error && <ErrorCard error={error} onDismiss={() => setError(null)} />}

      <div className={loading && report ? "results-dim" : undefined}>
        {report?.buyer_summary && (
          <BuyerSummaryCard
            summary={report.buyer_summary}
            image={report.image}
            onAskLlm={() => goTab("prompt")}
            askLlmNudge={promptNudge && !loading}
          />
        )}

        {report && (
          <>
            <LeviPanel notes={notes} onChange={setNotes} onAskLlm={() => goTab("prompt")} />
            <section id="workspace" className="panel">
              {headline && (
                <h3 style={{ marginTop: 0, fontFamily: '"Frank Ruhl Libre", serif', fontSize: 26 }}>
                  {headline}
                </h3>
              )}
              {tab === "report" && <ReportView report={report} />}
              {tab === "prompt" && (
                <PromptPanel
                  prompt={fullPrompt}
                  priorities={priorities}
                  onPriorities={setPriorities}
                  onGoChat={() => goTab("chat")}
                />
              )}
              {tab === "chat" && (
                <ChatPanel
                  report={report}
                  country={country}
                  euCountry={euCountry}
                  language={language}
                  settings={settings}
                  notesPrefix={enrichPrompt("", notes, priorities).trim()}
                  priorities={priorities}
                  onPriorities={setPriorities}
                  onNeedKey={() => goTab("settings")}
                />
              )}
              {tab === "settings" && (
                <SettingsPanel
                  settings={settings}
                  onChange={setSettings}
                  onGoChat={() => goTab("chat")}
                />
              )}
            </section>
          </>
        )}
      </div>

      {!report && tab === "settings" && (
        <section id="workspace" className="panel">
          <SettingsPanel settings={settings} onChange={setSettings} />
        </section>
      )}

      <footer className="footer">
        אוטוסקופ אינו תחליף לבדיקת מוסך, שמאי או מחירון לוי יצחק. הנתונים ממאגרים פתוחים
        של משרד התחבורה, NHTSA ו־RDW, ומקישורים לאתרים מסחריים בלי גרידה של תוכן בתשלום.
      </footer>
    </div>
  );
}
