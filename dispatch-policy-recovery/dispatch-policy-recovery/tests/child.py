"""Candidate-side loop (runs as an unprivileged user).

Reads one JSON state per line on stdin, answers with one JSON line
{"chosen": id} per state.  It never sees a decision before being asked."""
import importlib.util
import json
import sys

spec = importlib.util.spec_from_file_location("dispatcher", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
out = sys.stdout
sys.stdout = sys.stderr          # candidate prints must not corrupt the protocol
for line in sys.stdin:
    state = json.loads(line)
    try:
        ans = mod.choose(state)
    except Exception as exc:  # noqa: BLE001
        ans = None
        print(f"choose raised {exc!r}", file=sys.stderr)
    out.write(json.dumps({"chosen": ans if isinstance(ans, str) else None}) + "\n")
    out.flush()
