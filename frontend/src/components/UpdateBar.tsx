import { useEffect, useState } from "react";
import { fetchVersion, runRestart, runUpdate } from "../api";
import { saveSession, SessionState } from "../session";

export function UpdateBar(props: { session: SessionState; hasReport: boolean }) {
  const [info, setInfo] = useState<Awaited<ReturnType<typeof fetchVersion>> | null>(null);
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");

  useEffect(() => {
    let cancelled = false;
    let attempts = 0;
    function tick() {
      fetchVersion()
        .then((v) => {
          if (!cancelled) setInfo(v);
        })
        .catch(() => {
          if (cancelled) return;
          attempts += 1;
          window.setTimeout(tick, attempts < 8 ? 1500 : 8000);
        });
    }
    tick();
    return () => {
      cancelled = true;
    };
  }, []);

  async function update() {
    setBusy("update");
    setMsg("");
    try {
      saveSession({ ...props.session, autoGo: props.hasReport });
      const res = await runUpdate();
      setInfo(res);
      setMsg(res.ok ? "עודכן. מריצים ריסטארט…" : res.message);
      if (res.ok) await restart();
    } catch (e) {
      setMsg(e instanceof Error ? e.message : "עדכון נכשל");
    } finally {
      setBusy("");
    }
  }

  async function restart() {
    setBusy("restart");
    saveSession({ ...props.session, autoGo: props.hasReport });
    try {
      await runRestart();
    } catch {
      /* vite/uvicorn יתרעננו בטעינה מחדש */
    }
    const q = encodeURIComponent(props.session.query);
    window.location.href = `/?q=${q}&go=${props.hasReport ? "1" : "0"}`;
  }

  if (!info) return null;
  return (
    <div className={`update-bar ${info.update_available ? "has-update" : ""}`}>
      <span>
        גרסה {info.version}
        {info.update_available ? ` · יש גרסה חדשה ב-GitHub (${info.behind} קומיטים)` : " · מעודכן"}
      </span>
      <div className="row">
        {info.update_available && (
          <button className="primary" type="button" disabled={!!busy} onClick={update}>
            {busy === "update" ? "מושוך מ-GitHub…" : "עדכון"}
          </button>
        )}
        <button className="ghost" type="button" disabled={!!busy} onClick={restart}>
          {busy === "restart" ? "מרענן…" : "ריסטארט"}
        </button>
      </div>
      {msg && <small>{msg}</small>}
    </div>
  );
}
