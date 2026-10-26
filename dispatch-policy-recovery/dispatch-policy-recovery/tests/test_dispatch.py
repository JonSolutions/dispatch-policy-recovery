"""Verifier: replay held-out shifts through the submitted dispatcher.

Only /app/dispatcher.py is collected.  The true logs stay in this (root)
process; the candidate runs as an unprivileged user in a separate process and
is sent one state at a time, each with the true history up to that decision.
The graded quantity is the fraction of held-out decisions reproduced exactly.
"""
import json
import os
import pathlib
import resource
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path("/tests")
ARTIFACT = pathlib.Path("/app/dispatcher.py")
SHIFTS = sorted((ROOT / "heldout").glob("*.json"))
MIN_ACCURACY = 0.995
CPU_SECONDS = 600
UID = GID = 65534


def _limits():
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SECONDS, CPU_SECONDS))
    resource.setrlimit(resource.RLIMIT_AS, (2 * 1024 ** 3, 2 * 1024 ** 3))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    os.setgroups([])
    os.setgid(GID)
    os.setuid(UID)


def replay():
    work = pathlib.Path(tempfile.mkdtemp(prefix="disp-", dir="/tmp"))
    try:
        shutil.copyfile(ARTIFACT, work / "dispatcher.py")
        shutil.copyfile(ROOT / "child.py", work / "child.py")
        for p in (work, work / "dispatcher.py", work / "child.py"):
            os.chown(p, 0, 0)
            os.chmod(p, 0o555 if p.is_dir() else 0o444)
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/nonexistent", "PYTHONDONTWRITEBYTECODE": "1"}
        proc = subprocess.Popen(["python3", "-I", str(work / "child.py"), str(work / "dispatcher.py")],
                                cwd=str(work), env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, preexec_fn=_limits, bufsize=1)
        per_shift = {}
        try:
            for path in SHIFTS:
                shift = json.loads(path.read_text())
                byid = {j["id"]: j for j in shift["jobs"]}
                hits = 0
                for i, d in enumerate(shift["decisions"]):
                    arrived = {jid: j for jid, j in byid.items() if j["arrival"] <= d["time"] + 1e-9}
                    state = {"now": d["time"], "waiting": [byid[j] for j in d["waiting"]],
                             "history": shift["decisions"][:i], "jobs": arrived}
                    proc.stdin.write(json.dumps(state) + "\n")
                    proc.stdin.flush()
                    line = proc.stdout.readline()
                    if not line:
                        raise RuntimeError("dispatcher process stopped (crash or CPU limit)")
                    hits += json.loads(line).get("chosen") == d["chosen"]
                per_shift[path.stem] = (hits, len(shift["decisions"]))
        finally:
            try:
                proc.stdin.close()
            except Exception:  # noqa: BLE001
                pass
            proc.kill()
            proc.wait()
        return per_shift
    finally:
        shutil.rmtree(work, ignore_errors=True)


def test_artifact_present():
    assert ARTIFACT.is_file(), "missing /app/dispatcher.py"


def test_heldout_decisions():
    assert ARTIFACT.is_file(), "missing /app/dispatcher.py"
    per_shift = replay()
    hits = sum(h for h, _ in per_shift.values())
    total = sum(n for _, n in per_shift.values())
    acc = hits / total
    pathlib.Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
    pathlib.Path("/logs/verifier/metrics.json").write_text(json.dumps(
        {"accuracy": acc, "required": MIN_ACCURACY, "decisions": total,
         "per_shift": {k: {"matched": h, "decisions": n} for k, (h, n) in per_shift.items()}}, indent=1))
    assert acc >= MIN_ACCURACY, f"reproduced {hits}/{total} held-out decisions ({acc:.4f}); need {MIN_ACCURACY}"
