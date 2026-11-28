# KNELTaxStack — TSGCOO Seat Handoff (2026-11-28)

## Identity & access (TSGCOO seat)
- Git identity: name "TSYS Group COO" <TSGCOO@turnsys.com> (existing .gitconfig)
- Gitea SSH key: /data2/TSGCOO/.ssh/kneltaxstack_ed25519 (PENDING: add pubkey to TSGCOO Gitea account; git+ssh port 29418)
- Kubeconfig: /data2/TSGCOO/.kube/config (working cache; vault item creds/pfv-k8s-admin-kubeconfig is authoritative)
- NO sudo on this seat. `k3s ctr images import` is impossible here — build pipeline must end at a registry (see Gaps).

## Canonical paths
- Repo: /data2/TSGCOO/KNELTaxStack (branch scaffold/initial-stack @ d05e27c; untracked: k8s/kaniko-build.yaml)
- Build output: /data2/TSGCOO/.imagebuild-kneltaxstack
- Coordination (canonical): /data2/TSGCOO/MIGRATION-COORDINATION.md
- Old repo copy: /home/reachableceo/KNELTaxStack (delete after TSGCOO verification + founder approval)
- Git push lever (from reachableceo seat; unverified from TSGCOO until key registered):
  GIT_SSH_COMMAND="ssh -p 29418 -i /data2/TSGCOO/.ssh/kneltaxstack_ed25519 -o IdentitiesOnly=yes -o BatchMode=yes"
- Known server-side issue: git-receive-pack hang (push blocked) — pre-existing, unresolved, unrelated to seat.

## Project state
- Founder rulings in force: full MeF stack (OTS DEPRECATED — compute layer rework pending, Dockerfile still bakes ots/build);
  push to origin required; TDD red/green; Java 21 + JAXB MeF emitter approved (mef-emit/ scaffold present, uncommitted); batch Job = healthy terminal state.
- Proven docker-free build+test chain: kaniko Job (k8s/kaniko-build.yaml, hostPaths now point to /data2/TSGCOO — RE-APPLY before next build)
  → tar → (sudo gap) → registry path recommended. Images in node containerd: kneltaxstack-engine:20241128 + :20241128-k3s.
- Node networking: ultix interim LAN-registered (node-ip 192.168.3.78, flannel-iface ens18) — fleet-wide tailscale conversion is
  founder-ruled, fleet-scoped, TSGCOO-governed, NOT started. Interim fix rides a dynamic DHCP lease (churn risk).
- Open items: pod-DNS fix verified but engine smoke re-run on k3s-built tag pending; test-loop-in-k3s (t15) pending; GitOps blocked on push.

## Recommended next moves (ordered)
1. Register TSGCOO pubkey in Gitea (founder does this in UI, or via admin API from this seat once key works).
2. Stand up local OCI registry (k3s workload, kneltaxstack-dev or registry ns) → kaniko --destination=registry:5000/kneltaxstack-engine:tag
   → closes the sudo/ctr gap; node imagePullPolicy=Never workaround no longer needed.
3. Re-apply kaniko Job from new repo path; build mef-emit skeleton image (Java 21 + JAXB base) as first MeF artifact.
4. Fleet tailscale conversion CR (all 9 nodes, one-at-a-time, MTU test first) via TSGCOO-governed change flow.
5. DNS-53 pinning decision for kneltaxstack-dev (fleet DNS is Technitium-run; rule needed whether cluster DNS is authoritative there).
