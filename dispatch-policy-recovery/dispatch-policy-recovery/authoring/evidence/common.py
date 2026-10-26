"""Shared loaders for the evidence scripts (run from any directory)."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "authoring", "provenance"))
import plant as P  # noqa: E402


def load(kind):
    pat = f"{ROOT}/environment/logs/shift*.json" if kind == "visible" else f"{ROOT}/tests/heldout/heldout*.json"
    return [json.load(open(f)) for f in sorted(glob.glob(pat))]


def accuracy(streams, params=None):
    n = sum(len(s["decisions"]) for s in streams)
    return sum(P.replay(s, P.choose, params=params) * len(s["decisions"]) for s in streams) / n
