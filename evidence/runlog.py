#!/usr/bin/env python3
"""Run a command in an isolated HOME, log timestamp/duration/exit/redacted output."""
import json, os, re, subprocess, sys, time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG = ROOT / "evidence" / "log.jsonl"
ISO_HOME = ROOT / "isolated-home"

REDACTIONS = [
    (re.compile(r"https://vercel\.com/claim[^\s\"']*"), "https://vercel.com/claim/[REDACTED]"),
    (re.compile(r"(?i)(claimUrl|deploymentId|projectId|orgId|teamId|\"id\")(\s*[:=]\s*\")[^\"]+(\")"), r"\1\2[REDACTED]\3"),
    (re.compile(r"(?i)(claim[_-]?url|token|secret|password|api[_-]?key)(\s*[:=]\s*)\S+"), r"\1\2[REDACTED]"),
    (re.compile(r"\b[A-Za-z0-9_-]{32,}\b"), "[REDACTED-LONG-TOKEN]"),
]

def redact(text: str) -> str:
    for pat, rep in REDACTIONS:
        text = pat.sub(rep, text)
    return text

def run(label: str, argv: list[str], cwd: Path | None = None, timeout: int = 600,
        extra_env: dict | None = None) -> dict:
    env = dict(os.environ)
    env["HOME"] = str(ISO_HOME)
    env.pop("VERCEL_TOKEN", None)
    env.pop("VERCEL_ORG_ID", None)
    env.pop("VERCEL_PROJECT_ID", None)
    env["CI"] = ""  # temporary deploy is unavailable in CI per docs; keep honest non-CI shell
    env.pop("CI", None)
    if extra_env:
        env.update(extra_env)
    start = time.time()
    started = datetime.now(timezone.utc).isoformat()
    try:
        p = subprocess.run(argv, cwd=str(cwd or ROOT), env=env, capture_output=True, text=True, timeout=timeout)
        out, code = p.stdout + p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out = ((e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")) + f"\n[TIMEOUT after {timeout}s]"
        code = -1
    dur = round(time.time() - start, 2)
    entry = {
        "label": label, "started_utc": started, "duration_s": dur,
        "argv": argv, "exit_code": code,
        "output_redacted": redact(out.strip())[:6000],
    }
    m = re.search(r"https://vercel\.com/claim[^\s\"']*", out)
    if m:
        priv = ROOT / "claim" / os.environ.get("PRIVATE_CLAIM_FILE", "PRIVATE-claim-url.txt")
        priv.parent.mkdir(exist_ok=True)
        priv.write_text(m.group(0) + "\n")
        priv.chmod(0o600)
    with LOG.open("a") as f:
        f.write(json.dumps(entry) + "\n")
    print(f"[{label}] exit={code} {dur}s")
    print(redact(out.strip())[:3000])
    return entry

if __name__ == "__main__":
    label = sys.argv[1]
    argv = sys.argv[2:]
    if argv and argv[0] == "--":
        argv = argv[1:]
    run(label, argv)
