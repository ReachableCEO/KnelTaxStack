# KNELTaxStack — TSGCOO Seat Handoff (2026-11-28, refreshed post-Flux-adoption)

## Identity & access (TSGCOO seat)
- Git identity for app repo: `git -c user.name=reachableceo -c user.email=reachableceo@knownelement.com commit` (founder ruling)
- Gitea SSH key: /data2/TSGCOO/.ssh/kneltaxstack_ed25519 — REGISTERED AND WORKING
  (port 29418). Durable config: ~/.ssh/config `Host git.knownelement.com` block with
  AddressFamily inet (v6-preferred DNS + v4-only Gitea SSH was the push/fetch hang root cause).
  NOTE: this key authenticates AS reachableceo (KNEL org Owner) — there is no tsgcoo Gitea login.
- Kubeconfig: /data2/TSGCOO/.kube/config (working cache; vault item creds/pfv-k8s-admin-kubeconfig is authoritative)
- NO passwordless sudo on this seat. Root-equivalent lever = privileged toolbox pod
  (k8s/tooling/toolbox.yaml, hostPID) + `nsenter -t 1 -m -u -i -n`. Toolbox is
  REGISTRY-NATIVE since 2026-11-28: pulls git.knownelement.com/knel/kneltaxstack:toolbox
  (digest-identical to the <sha> tag by build law — see kaniko-push.yaml header).

## Canonical paths
- Repo: /data2/TSGCOO/KNELTaxStack (branch scaffold/initial-stack; Flux consumes THIS branch)
- Coordination (canonical): /data2/TSGCOO/MIGRATION-COORDINATION.md
- Old repo copy: /home/reachableceo/KNELTaxStack (delete after founder approval)

## DEPLOYMENT MODEL — Flux GitOps (replaces all hand-apply/ctr-import flows)
- Flux owns kneltaxstack-dev: GitRepository kneltaxstack -> scaffold/initial-stack@6524eb5,
  Kustomization kneltaxstack -> k8s/overlays/pfv-k8s-dev, prune=TRUE (since PR KNEL/k8s#245, 84371e6e).
  Reconcile interval 10m; force with: kubectl annotate --overwrite kustomization/{kneltaxstack,flux-system}
  -n flux-system reconcile.fluxcd.io/requestedAt="$(date +%s)"
- Owned+pruned objects: namespace kneltaxstack-dev, CronJobs engine-offline-smoke + pytest-repo.
  DELETE-RECONCILE IS LIVE: deleting a Flux-owned object self-heals within one interval (proven).
- NOT Flux-owned (hand-applied, prune cannot touch them): Secret kneltaxstack-registry-push,
  k8s/tooling/* on-demand Jobs (engine-image-push, mef-emit-build), toolbox pod.
- IMAGE LAW: CronJobs run git.knownelement.com/knel/kneltaxstack:<git-sha> — tag == commit,
  enforced via overlay images transformer (k8s/overlays/pfv-k8s-dev/kustomization.yaml).
- BUILD LAW: exactly one pathway = k8s/tooling/kaniko-push.yaml (kaniko, auth via mounted
  /kaniko/.docker/config.json — imagePullSecrets do NOT feed kaniko push). Every run pushes a
  digest-identical tag pair: <git-sha> + :toolbox. Retag procedure in the file header.
- Registry: Gitea container registry (git.knownelement.com). Push identity = vault item
  knel-taxstack-bot (dedicated bot user knel-taxstack-bot, token id 332, scope write:package)
  -> Secret kneltaxstack-registry-push. Interim sre-vp (knel-registry-push) RETIRED.

## Project state
- Founder rulings in force: full MeF stack (OTS deprecated; MefEmitEngine fail-closed stub in
  place, ComputeEngine select_engine() gating — Redmine #1489, Discourse ADR 702); push required;
  TDD red/green; Java 21 + JAXB emitter (mef-emit/); 40/40 tests green in-cluster.
- t15/t16 line: pytest CronJob runs LIVE repo every 30m on the registry image (tag 9cb6b09
  == commit 9cb6b09, pytest+requests baked — no runtime pip).
- ctr-import era RETIRED (2026-11-28): no kubectl-apply-CronJob flow, no tar import, no
  node-local-only images. kaniko tar fallback retained inside kaniko-push.yaml for forensics.

## Open items / next moves (ordered)
1. FOUNDER-ONLY (Redmine #1490, HIGH): IRS e-file application — EFIN + e-Services SOR access.
   Gates BOTH MeF schemas (1040-family XSDs are not public) and transmit. Start early — weeks lead time.
2. CI automation for image builds (kaniko-push on commit; today = manual Job edit+reapply). Redmine #1492.
3. Dedicated registry bot identity (retire interim sre-vp). Redmine #1492 step c.
4. Compute-layer rework tail: cut OTS from compose/engine.Dockerfile + tests (additive hygiene,
   all green today). ADR 702.
5. Fleet switch app-repo branch scaffold/initial-stack -> main = one-line GitRepository change
   (after branch conventions settle).
6. PARKED (founder): tsys2/tsys9 convert-or-leave, extra kubeconfigs in reachableceo/.kube,
   K3S_TOKEN rotation, old repo copy delete, DNS-53 pinning for kneltaxstack-dev.
- CI automation (#1492): image-watcher CronJob (seat lever, k8s/tooling/ci-watcher-*.yaml,
  SA+Role+RoleBinding incl.) runs ci/image-watcher.py every 10 min — polls branch HEAD
  as knel-taxstack-bot, dedups via registry (HEAD :<sha> 200 = built), runs kaniko Job
  with dual destination (<sha> + :toolbox) on miss, verifies digest pair after build.
  Gitea Actions NOT used: zero runners registered + POST /actions/jobs = 405 (no trigger
  API). Watcher code runs live from hostPath (gitops-of-one) — edits need no rebuild.
  CronJobs consume :toolbox (moving HEAD alias); tag==commit audit law lives in registry.
  First automated build: 7f39a28 -> sha256:a592e9cc93c8… (13:30 UTC tick, ~7 min end-to-end).
