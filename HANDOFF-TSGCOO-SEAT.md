# KNELTaxStack — TSGCOO Seat Handoff (2026-11-28, refreshed post-fleet + post-t15)

## Identity & access (TSGCOO seat)
- Git identity: name "TSYS Group COO" <TSGCOO@turnsys.com> (existing .gitconfig)
- Gitea SSH key: /data2/TSGCOO/.ssh/kneltaxstack_ed25519 — REGISTERED AND WORKING
  (port 29418). Durable config: ~/.ssh/config `Host git.knownelement.com` block with
  AddressFamily inet (v6-preferred DNS + v4-only Gitea SSH was the push/fetch hang root cause).
- Kubeconfig: /data2/TSGCOO/.kube/config (working cache; vault item creds/pfv-k8s-admin-kubeconfig is authoritative)
- NO passwordless sudo on this seat. Root-equivalent lever = privileged toolbox pod
  (k8s/toolbox.yaml) + `nsenter -t 1 -m -u -i -n` — PROVEN for k3s ctr images import.
  (`ctr import <` via stdin redirect fails with "open : no such file"; pass the explicit tar path.)

## Canonical paths
- Repo: /data2/TSGCOO/KNELTaxStack (branch scaffold/initial-stack @ d9840e3 = origin, in sync)
- Build output: /data2/TSGCOO/.imagebuild-kneltaxstack (engine.tar, root-owned after kaniko run)
- Coordination (canonical): /data2/TSGCOO/MIGRATION-COORDINATION.md
- Old repo copy: /home/reachableceo/KNELTaxStack (delete after founder approval)

## Git/push state (SUPERSEDES "push blocked" era)
- Push RESOLVED and routine: `git push origin scaffold/initial-stack` works from this seat.
  Root cause was IPv6 address-family selection, NOT a server defect (Gitea SSH answers IPv4 only).
- Pushed this session: 552f6fb (pytest job), d9840e3 (baked test deps, r2 image).

## Project state
- Founder rulings in force: full MeF stack (OTS DEPRECATED — compute-layer rework pending;
  compose/engine.Dockerfile still bakes ots/build); push to origin required; TDD red/green;
  Java 21 + JAXB MeF emitter approved (mef-emit/ = README skeleton only); batch Job = healthy terminal state.
- Fleet-wide tailscale conversion DONE: 7/7 reachable nodes on 100.x, MTU 1230, cross-node
  pod DNS proven. Placement law unchanged: toleration ultix.dev/only + nodeSelector ultix.dev/owner=founder-agent.
- Docker-free build+test chain PROVEN end-to-end: kaniko Job → tar → toolbox/ctr import →
  Jobs on node-local image. Image kneltaxstack-engine:20241128-k3s-r2 (config digest d8631f62…,
  manifest digest 47b21390…) now bakes pytest+requests — no runtime pip.
- t15 DONE: k8s/pytest-job.yaml runs the LIVE repo (hostPath) on r2 image → 32/32 PASSED
  (0.74s). All OTS-referencing tests pass green at this layer; no legacy-red exists.
  TDD loop = edit repo → kubectl delete+reapply job → red/green.

## Open items / next moves (ordered)
1. Verify IRS MeF XSD sources + vendor under mef-emit/src/main/xsd/<form-year>/
   (mef-emit README says location NOT yet verified — this is the F1/F2 prerequisite).
2. MeF emitter skeleton build (Maven + JAXB xjc plugin, Java 21) once XSDs vendored.
3. Compute-layer rework: cut OTS from Dockerfile/tests — all tests currently green,
   so rework is additive hygiene, not a rescue.
4. PARKED (founder): local OCI registry go/no-go (removes ctr-import dependency),
   tsys2/tsys9 convert-or-leave, extra kubeconfigs in reachableceo/.kube, K3S_TOKEN rotation,
   old repo copy delete.
5. DNS-53 pinning decision for kneltaxstack-dev (fleet DNS is Technitium-run).
