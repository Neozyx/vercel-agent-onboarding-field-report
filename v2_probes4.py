#!/usr/bin/env python3
"""v2 batch 4: audit v1 site + env-leak check + framework detection probe."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "evidence"))
os.environ["PRIVATE_CLAIM_FILE"] = "PRIVATE-claim-url-v2-probes.txt"
from runlog import run
V = ["npx", "-y", "vercel@latest"]

# audit the claimed v1 site (public URL, read-only)
run("v2-audit-v1-site-http",
    ["python3", "http_probe.py", "https://instant-zinc-u3stfht.tmp.now", "/", "/og.png", "/nope-not-here"],
    timeout=90)
run("v2-audit-v1-site-local", ["bash", "-c",
    "python3 - <<'PY'\n"
    "import re\n"
    "h=open('site/index.html').read()\n"
    "print('html_bytes',len(h.encode()))\n"
    "print('lang',bool(re.search(r'<html lang=',h)),'viewport', 'name=\"viewport\"' in h,"
    "'skip_link','Skip to content' in h,'h1_count',len(re.findall(r'<h1',h)),"
    "'img_tags',len(re.findall(r'<img',h)),'buttons',len(re.findall(r'<button',h)),"
    "'aria_pressed',h.count('aria-pressed'),'details',len(re.findall(r'<details',h)))\n"
    "print('og_image_abs', bool(re.search(r'og:image\" content=\"https://',h)))\n"
    "print('external_scripts', len(re.findall(r'<script src',h)), 'external_css', len(re.findall(r'rel=\"stylesheet\"',h)))\n"
    "PY"], timeout=60)

# env canary must not appear in static client files of node probe deploy
run("v2-env-canary-client-check", ["bash", "-c",
    "grep -r 'canary-not-a-secret' probe-v2-node/index.html probe-v2-node/package.json || echo 'canary absent from static client files (only function env)'"],
    timeout=30)

# framework detection: package.json with a build script, no framework dep
fw = ROOT / "probe-v2-framework"; fw.mkdir(exist_ok=True)
(fw / "package.json").write_text(json.dumps({
    "name": "probe-v2-framework", "version": "1.0.0", "private": True,
    "scripts": {"build": "mkdir -p dist && cp index.html dist/index.html"}}))
(fw / "index.html").write_text("<!doctype html><title>fw</title><h1>framework detection probe</h1>\n")
e = run("v2-deploy-framework-detection", V + ["deploy", "probe-v2-framework", "--temporary", "-y"], timeout=240)
m = re.search(r"https://[a-z0-9-]+\.tmp\.now", e["output_redacted"])
if m:
    run("v2-http-framework-detection", ["python3", "http_probe.py", m.group(0), "/", "/dist/", "/dist/index.html"], timeout=90)
print("batch4 done")
