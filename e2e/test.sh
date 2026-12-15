#!/usr/bin/env bash
# Inside the container. /plugin = this repo (read-only). BOUNDLESS_API_KEY, if set, enables the real-gateway checks.
# Checks: (1) catalog admission gate, (2) install from git + enable, (3) provider registered and live model list,
# (4) real chat with a terminal tool call on each model in E2E_MODELS.
set -uo pipefail
fail=0
step(){ echo; echo "=== $*"; }
redact(){ if [ -n "${BOUNDLESS_API_KEY:-}" ]; then sed "s/${BOUNDLESS_API_KEY}/***/g"; else cat; fi; }
hermes --version 2>&1 | head -1

step "1 hermes plugins validate"
out=$(hermes plugins validate /plugin --install-deps 2>&1)
echo "$out" | grep -q 'Validation passed' && echo PASS || { echo FAIL; echo "$out" | tail -20; fail=1; }

step "2 install from a git repo and enable"
rm -rf /tmp/repo && cp -R /plugin /tmp/repo && rm -rf /tmp/repo/.git && cd /tmp/repo \
 && git init -q && git add -A && git -c user.email=e2e@local -c user.name=e2e commit -qm e2e && cd /
out=$(hermes plugins install file:///tmp/repo --enable 2>&1)
echo "$out" | grep -q 'Plugin boundless enabled' && echo PASS || { echo FAIL; echo "$out" | tail -5; fail=1; }

step "3 provider registered, live model list"
PY=$(for p in "$HERMES_HOME"/installs/*/environments/*/venv/bin/python3; do "$p" -c 'import ruamel' 2>/dev/null && echo "$p" && break; done)
(cd /opt/hermes && "$PY" - <<'PY') 2>&1 | redact || fail=1
import os, sys
sys.path.insert(0, "/opt/hermes")
from hermes_cli.plugins import discover_plugins
discover_plugins()
from providers import get_provider_profile
p = get_provider_profile("boundless")
assert p is not None, "provider boundless not registered"
print("profile:", p.name, p.base_url, p.api_mode)
nokey = p.fetch_models(api_key=None) or []
print("models without a key:", len(nokey))
assert nokey, "empty list without a key"
key = os.environ.get("BOUNDLESS_API_KEY")
if key:
    ids = p.fetch_models(api_key=key) or []
    print("models for this key:", len(ids))
    assert ids, "empty list with a key"
    print("context window of", ids[0], "=", p.live_context_length(ids[0], api_key=key))
print("PASS")
PY

step "4 real chat + terminal tool call"
if [ -z "${BOUNDLESS_API_KEY:-}" ]; then echo "SKIP (no BOUNDLESS_API_KEY)"; else
  for M in ${E2E_MODELS:-deepseek/deepseek-v4.1-flash-1214 z-ai/glm-5.3-flash}; do
    out=$(cd /tmp && timeout 300 hermes chat --provider boundless -m "$M" -t terminal --yolo --oneshot \
      -q "Use the terminal tool to run printf 'boundless-%s' ready, then report the output." 2>&1)
    if echo "$out" | grep -q 'boundless-ready'; then echo "PASS $M"; else echo "FAIL $M"; echo "$out" | redact | tail -5; fail=1; fi
  done
fi
echo; [ $fail = 0 ] && echo "ALL PASS" || echo "SOME CHECKS FAILED"
exit $fail
