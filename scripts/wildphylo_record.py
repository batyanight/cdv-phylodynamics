"""Which wildphylo a build ran with: its version and the commit it was installed from."""
import importlib.metadata
import json


def record():
    dist = importlib.metadata.distribution("wildphylo")
    commit = "unavailable"
    raw = dist.read_text("direct_url.json")
    if raw:
        commit = json.loads(raw).get("vcs_info", {}).get("commit_id", commit)
    return {"version": dist.version, "commit": commit}
