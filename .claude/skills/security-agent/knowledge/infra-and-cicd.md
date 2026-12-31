# knowledge/infra-and-cicd.md — infra + CI/CD (with DevOps)

Kubernetes/AKS: non-root, readOnlyRootFilesystem, drop ALL caps, no privileged/hostNetwork/hostPID/
hostPath, seccomp, resource limits, PSS restricted; RBAC least-privilege (no cluster-admin for apps,
no wildcard verbs, disable default SA token automount); default-deny NetworkPolicies then allows,
restrict egress, block cloud metadata from pods; secrets via Key Vault CSI/sealed, etcd encrypted;
ADMISSION CONTROL (OPA Gatekeeper/Kyverno) to enforce policy at deploy; RUNTIME DETECTION (Falco) on
sensitive clusters; confidential nodepools attested + workloads actually scheduled there.
Terraform/IaC: no public storage/0.0.0.0/0 on SSH/DB, encryption at rest, scoped ingress CIDRs,
least-privilege managed identities, remote encrypted state w/ locking; run tfsec/checkov/terrascan;
before destructive apply: data?/backup?/rollback?
Containers: minimal/distroless pinned by digest; scan (trivy); no secrets in layers; multi-stage;
non-root; sign (cosign) + verify in deploy.
Cloud (Azure): managed identities over keys; Key Vault RBAC + soft-delete/purge protection; private
endpoints; NSG/firewall default-deny; diagnostic logging + Defender; MFA/conditional access on admin;
no over-broad roles; storage/DB not public.
Network: TLS everywhere incl service-to-service (mTLS); cert rotation; WAF + DDoS on public ingress;
segmentation; bastion, no direct prod SSH.
CI/CD (GitHub Actions + OIDC): OIDC short-lived scoped creds (not long-lived secrets); least-privilege
permissions: per workflow; SHA-pin third-party actions; never run untrusted PR code with secret
access (poisoned pipeline); sign artifacts + SLSA provenance; in-pipeline SAST/deps/IaC/image scans
gated on Critical/High. The pipeline's own supply chain is a top target.
