#!/usr/bin/env python3
"""ci/image-watcher.py — KNELTaxStack build CI (Redmine #1492).

Polls the Gitea repo for a new HEAD commit on the tracked branch; if that
commit has no image tagged <sha> in the Gitea OCI registry, runs the kaniko
build Job (dual-destination law: <sha> + :toolbox, digest-identical) and
verifies the registry serves it.

Design laws:
- DEDUP STATE = the registry itself (HEAD :<sha> 200 = already built). The
  optional /out/ci-watcher-state.json is diagnostics only, never gating.
- The watcher runs the CURRENT repo code from the hostPath mount (gitops-of-
  one): edits to this file go live on the next cron tick, no rebuild needed.
- kaniko-push.yaml remains the seat-level manual lever; the Job spec below is
  its cluster-side CI mirror — keep destinations/args in sync (cross-ref in
  that file's header).
- Deploy semantics: CronJobs consume :toolbox (moving HEAD alias, Always pull);
  tag==commit audit law lives in the registry (every build also tagged <sha>).
- Scope: build+push ONLY. This script never writes to git.
"""
import json
import os
import re
import sys
import time
import base64
import urllib.parse

import requests

REG_BASE = "https://git.knownelement.com"
REPO_OWNER_REPO = "KNEL/KNELTaxStack"
BRANCH = os.environ.get("CI_BRANCH", "scaffold/initial-stack")
REG_REPO = os.environ.get("CI_REG_REPO", "knel/kneltaxstack")
K8S_API = "https://kubernetes.default.svc"
NS = "kneltaxstack-dev"
BUILD_JOB = "engine-image-push"
STATE_PATH = "/out/ci-watcher-state.json"

REG_USER = os.environ["REG_USER"]
REG_TOKEN = os.environ["REG_TOKEN"]
TOKEN = None
with open("/var/run/secrets/kubernetes.io/serviceaccount/token") as f:
    TOKEN = f.read().strip()
CA = "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt"

K8S = requests.Session()
K8S.verify = CA
K8S.headers["Authorization"] = f"Bearer {TOKEN}"


def log(*a):
    print(*a, flush=True)


def api(method, path, **kw):
    kw.setdefault("timeout", 30)
    r = K8S.request(method, K8S_API + path, **kw)
    return r


def registry_token():
    q = urllib.parse.urlencode({
        "scope": f"repository:{REG_REPO}:pull,push",
        "service": "container_registry",
    })
    r = requests.get(f"{REG_BASE}/v2/token?{q}", auth=(REG_USER, REG_TOKEN), timeout=30)
    r.raise_for_status()
    return r.json()["token"]


def registry_head(rt, tag):
    r = requests.head(
        f"{REG_BASE}/v2/{REG_REPO}/manifests/{tag}",
        headers={
            "Authorization": f"Bearer {rt}",
            "Accept": ", ".join([
                "application/vnd.oci.image.index.v1+json",
                "application/vnd.docker.distribution.manifest.list.v2+json",
                "application/vnd.docker.distribution.manifest.v2+json",
                "application/vnd.oci.image.manifest.v1+json",
            ]),
        },
        timeout=30,
        allow_redirects=False,
    )
    return r.status_code, r.headers.get("Docker-Content-Digest", "")


def head_sha():
    r = requests.get(
        f"{REG_BASE}/{REPO_OWNER_REPO}.git/info/refs?service=git-upload-pack",
        auth=(REG_USER, REG_TOKEN), timeout=30)
    r.raise_for_status()
    m = re.search(rb"([0-9a-f]{40}) refs/heads/" + BRANCH.encode(), r.content)
    return m.group(1).decode() if m else None


def job_spec(sha7):
    """kaniko build Job — cluster-side CI mirror of k8s/tooling/kaniko-push.yaml."""
    img = f"{REG_BASE.split('//', 1)[1]}/{REG_REPO}"
    return {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {"name": BUILD_JOB, "namespace": NS,
                     "labels": {"app": "kneltaxstack-imagepush"}},
        "spec": {
            "backoffLimit": 0,
            "activeDeadlineSeconds": 600,
            "template": {
                "metadata": {"labels": {"app": "kneltaxstack-imagepush"}},
                "spec": {
                    "restartPolicy": "Never",
                    "automountServiceAccountToken": False,
                    "tolerations": [{"key": "ultix.dev/only", "operator": "Exists",
                                     "effect": "NoSchedule"}],
                    "nodeSelector": {"ultix.dev/owner": "founder-agent"},
                    "containers": [{
                        "name": "kaniko",
                        "image": "gcr.io/kaniko-project/executor:debug",
                        "args": [
                            "--dockerfile=/workspace/compose/engine.Dockerfile",
                            "--context=dir:///workspace",
                            f"--destination={img}:{sha7}",
                            f"--destination={img}:toolbox",
                            "--tar-path=/output/engine.tar",
                            "--cache=false",
                        ],
                        "volumeMounts": [
                            {"name": "repo", "mountPath": "/workspace"},
                            {"name": "out", "mountPath": "/output"},
                            {"name": "pushcreds", "mountPath": "/kaniko/.docker",
                             "readOnly": True},
                        ],
                    }],
                    "volumes": [
                        {"name": "repo", "hostPath": {
                            "path": "/data2/TSGCOO/KNELTaxStack", "type": "Directory"}},
                        {"name": "out", "hostPath": {
                            "path": "/data2/TSGCOO/.imagebuild-kneltaxstack",
                            "type": "DirectoryOrCreate"}},
                        {"name": "pushcreds", "secret": {
                            "secretName": "kneltaxstack-registry-push",
                            "items": [{"key": ".dockerconfigjson",
                                       "path": "config.json"}]}},
                    ],
                    "imagePullSecrets": [{"name": "kneltaxstack-registry-push"}],
                },
            },
        },
    }


def run_build(sha7):
    api("DELETE", f"/apis/batch/v1/namespaces/{NS}/jobs/{BUILD_JOB}")
    # DELETE is async — wait until the old Job is truly gone before POSTing,
    # else the POST 409s with 'object is being deleted'.
    for _ in range(15):
        time.sleep(2)
        if api("GET", f"/apis/batch/v1/namespaces/{NS}/jobs/{BUILD_JOB}").status_code == 404:
            break
    r = None
    for attempt in range(3):
        r = api("POST", f"/apis/batch/v1/namespaces/{NS}/jobs",
                json=job_spec(sha7))
        if r.status_code in (200, 201):
            break
        log(f"JOB POST attempt {attempt + 1} failed {r.status_code}: {r.text[:200]}")
        time.sleep(5)
    if r is None or r.status_code not in (200, 201):
        log("JOB POST FAILED after retries")
        return False
    log(f"build job posted for {sha7}; polling…")
    deadline = time.time() + 420
    while time.time() < deadline:
        time.sleep(10)
        j = api("GET", f"/apis/batch/v1/namespaces/{NS}/jobs/{BUILD_JOB}")
        if j.status_code != 200:
            log(f"job GET {j.status_code}; continuing poll")
            continue
        st = j.json().get("status", {})
        conds = {c["type"]: c["status"] for c in st.get("conditions", []) or []}
        if conds.get("Complete") == "True":
            log(f"build job Complete for {sha7}")
            return True
        if conds.get("Failed") == "True":
            p = api("GET", f"/apis/batch/v1/namespaces/{NS}/pods",
                    params={"labelSelector": f"job-name={BUILD_JOB}"})
            for it in (p.json().get("items") or []):
                nm = it["metadata"]["name"]
                lg = api("GET", f"/apis/batch/v1/namespaces/{NS}/pods/{nm}/log")
                body = lg.text or ""
                hits = [l for l in body.splitlines()
                        if re.search(r"error|failed|UNAUTHORIZED|denied", l, re.I)]
                log(f"pod {nm} failure lines: {hits[-5:]}")
            return False
    log("build poll TIMEOUT (420s)")
    return False


def write_state(d):
    try:
        with open(STATE_PATH, "w") as f:
            json.dump(d, f)
    except OSError as e:
        log(f"state write skipped ({e}); registry remains dedup source of truth")


def main():
    sha = head_sha()
    if not sha:
        log(f"WATCH: no sha advertised for refs/heads/{BRANCH}")
        sys.exit(1)
    sha7 = sha[:7]
    try:
        rt = registry_token()
        code, digest = registry_head(rt, sha7)
    except Exception as e:
        log(f"registry check failed: {e}")
        sys.exit(1)
    if code == 200:
        log(f"WATCH: {sha7} already built (digest {digest[:19]}…); nothing to do")
        write_state({"last_sha": sha, "status": "already-built",
                     "ts": int(time.time())})
        return
    log(f"WATCH: {sha7} not in registry — building")
    ok = run_build(sha7)
    if not ok:
        write_state({"last_sha": sha, "status": "build-failed",
                     "ts": int(time.time())})
        sys.exit(1)
    rt = registry_token()
    code, digest = registry_head(rt, sha7)
    if code != 200:
        log(f"POST-BUILD VERIFY FAILED: registry HEAD {sha7} -> {code}")
        sys.exit(1)
    code2, d2 = registry_head(rt, "toolbox")
    pair_ok = (d2 == digest)
    log(f"VERIFIED: {sha7} -> {digest[:19]}… | toolbox digest-match={pair_ok}")
    write_state({"last_sha": sha, "status": "built", "digest": digest,
                 "toolbox_match": pair_ok, "ts": int(time.time())})
    if not pair_ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
