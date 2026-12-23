#!/usr/bin/env python3
"""v2 probes batch 3 (resume batch2): dev/build local, deploy variants, HTTP behavior.
All logged via runlog, isolated HOME, no credentials. Canary env value is not a secret."""
import json, os, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "evidence"))
os.environ["PRIVATE_CLAIM_FILE"] = "PRIVATE-claim-url-v2-probes.txt"
from runlog import run

V = ["npx", "-y", "vercel@latest"]
static = ROOT / "probe-v2-static"
node = ROOT / "probe-v2-node"
# function returns env canary + runtime facts so we can test --env on temporary deploys
(node / "api" / "hello.js").write_text(
    "export default (req, res) => { res.status(200).json({"
    "hello: 'from a serverless function', runtime: process.version,"
    "canary: process.env.PROBE_CANARY || null,"
    "region: process.env.VERCEL_REGION || null,"
    "env: process.env.VERCEL_ENV || null}); };\n")

# 1. dev server local (batch2 aborted here)
run("v2-dev-local", ["bash", "-c",
    "setsid npx -y vercel@latest dev --listen 4789 > /tmp/v2-dev.log 2>&1 & DEV=$!; "
    "CODE=000; for i in $(seq 1 25); do CODE=$(curl -s -o /tmp/v2-dev-body.html -w '%{http_code}' http://127.0.0.1:4789/ 2>/dev/null); [ \"$CODE\" = 200 ] && break; sleep 1; done; "
    "echo \"dev http_code=$CODE after ~${i}s\"; curl -s -I http://127.0.0.1:4789/ | head -8; "
    "head -c 200 /tmp/v2-dev-body.html; echo; kill -TERM -$DEV 2>/dev/null; sleep 1; tail -6 /tmp/v2-dev.log"],
    cwd=static, timeout=90)

# 2. build node project unauthenticated
run("v2-build-node-unauth", V + ["build"], cwd=node, timeout=120)

# 3. deploy static with --json (machine-readable output test)
e = run("v2-deploy-json-temporary", V + ["deploy", "probe-v2-static", "--temporary", "-y", "--json"], timeout=180)
m = re.search(r"https://[a-z0-9-]+\.tmp\.now", e["output_redacted"])
static_url = m.group(0) if m else None
print("STATIC_URL", static_url)
# does --json carry expiry/claim fields?
out = e["output_redacted"]
print("JSON_FIELDS expiresAt:", "expiresAt" in out, "claimUrl:", "claimUrl" in out,
      "deploymentUrl/url:", bool(re.search(r'"(deploymentUrl|url)"', out)))

if static_url:
    run("v2-http-static-behavior",
        ["python3", "http_probe.py", static_url, "/", "/old", "/alias", "/nope-not-here", "/index.html"],
        timeout=90)
    run("v2-inspect-anonymous-url", V + ["inspect", static_url], timeout=90)
    run("v2-wait-anonymous-url", V + ["deploy", "wait", static_url, "--timeout", "30s"], timeout=90)

# 4. single file deploy
e = run("v2-deploy-single-file", V + ["deploy", "probe-v2-single/only.html", "--temporary", "-y"], timeout=180)
m = re.search(r"https://[a-z0-9-]+\.tmp\.now", e["output_redacted"])
if m:
    run("v2-http-single-file", ["python3", "http_probe.py", m.group(0), "/", "/only.html", "/only"], timeout=90)

# 5. node + serverless function + env canary
e = run("v2-deploy-node-api-env", V + ["deploy", "probe-v2-node", "--temporary", "-y",
        "--env", "PROBE_CANARY=canary-not-a-secret-1626"], timeout=240)
m = re.search(r"https://[a-z0-9-]+\.tmp\.now", e["output_redacted"])
node_url = m.group(0) if m else None
print("NODE_URL", node_url)
if node_url:
    run("v2-http-node-api-cold-warm",
        ["python3", "http_probe.py", node_url, "/api/hello", "/api/hello", "/api/hello", "/", "/api/missing"],
        timeout=120)

# 6. 5MB asset deploy + fetch
e = run("v2-deploy-big-5mb", V + ["deploy", "probe-v2-big", "--temporary", "-y"], timeout=240)
m = re.search(r"https://[a-z0-9-]+\.tmp\.now", e["output_redacted"])
if m:
    run("v2-http-big-asset", ["python3", "http_probe.py", m.group(0), "/", "/blob.bin"], timeout=120)

print("batch3 done")
