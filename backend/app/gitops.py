from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .config import APP_VERSION, GITHUB_REPO

ROOT = Path(__file__).resolve().parents[2]


def _git(*args: str, timeout: int = 90) -> tuple[int, str, str]:
    git = shutil.which("git")
    if not git:
        return 127, "", "git לא מותקן"
    r = subprocess.run(
        [git, "-C", str(ROOT), *args],
        capture_output=True,
        text=True,
        timeout=timeout,
        encoding="utf-8",
        errors="replace",
    )
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def version_payload() -> dict:
    code, head, err = _git("rev-parse", "HEAD")
    local = head if code == 0 else None
    _git("remote", "get-url", "origin")
    fetch_code, _, fetch_err = _git("fetch", "origin", "--quiet")
    behind = 0
    remote = None
    branch = "main"
    bcode, bname, _ = _git("rev-parse", "--abbrev-ref", "HEAD")
    if bcode == 0 and bname:
        branch = bname
    rcode, rhead, _ = _git("rev-parse", f"origin/{branch}")
    if rcode == 0:
        remote = rhead
        ccode, count, _ = _git("rev-list", "--count", f"HEAD..origin/{branch}")
        if ccode == 0 and count.isdigit():
            behind = int(count)
    return {
        "version": APP_VERSION,
        "repo": GITHUB_REPO,
        "git_available": shutil.which("git") is not None,
        "is_repo": (ROOT / ".git").exists(),
        "branch": branch,
        "local_sha": local,
        "remote_sha": remote,
        "behind": behind,
        "update_available": behind > 0,
        "fetch_ok": fetch_code == 0,
        "error": err or fetch_err if not local else None,
    }


def pull_latest() -> dict:
    status = version_payload()
    if not status["git_available"]:
        return {"ok": False, "message": "Git לא מותקן במחשב. התקינו והריצו שוב.", **status}
    if not status["is_repo"]:
        return {"ok": False, "message": "התיקייה עדיין לא מחוברת ל-GitHub.", **status}
    code, out, err = _git("pull", "--ff-only", "origin", status["branch"])
    ok = code == 0
    after = version_payload()
    return {
        "ok": ok,
        "message": out or err or ("עודכן" if ok else "git pull נכשל"),
        "log": "\n".join(x for x in (out, err) if x),
        **after,
    }
