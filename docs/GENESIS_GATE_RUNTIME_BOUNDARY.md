# Genesis / Gate / Runtime Assurance Boundary

Status: integration boundary record; no runtime execution path is added by this document.

## Responsibilities

1. Genesis constructs and hashes the task envelope.
2. Sovereignty AI Gate validates the envelope, evaluates policy, and issues the authorization decision.
3. Runtime Assurance evaluates principal capabilities and policy at the execution boundary.
4. The orchestrator maps an already-authorized decision to dispatch, reject, or human escalation.
5. SCAR/evidence storage records the decision and execution receipt.

## Non-negotiable invariants

- A Genesis digest is integrity metadata, not authorization.
- A Genesis \`approval_id\` is not a Gate authorization.
- Only the Gate policy boundary may authorize.
- Council evaluation is evidence only; it cannot authorize, mutate policy, or grant capabilities.
- Runtime Assurance must independently validate principal identity, capability, scope, network boundary, and audit state before dispatch.
- Missing, stale, mismatched, malformed, or unverifiable evidence fails closed.
- No adapter may bypass the principal or policy-engine checks.
- No direct push to a protected/base branch is permitted by the integration.

## Current compatibility observations

- Genesis currently uses canonical JSON SHA-256 hex for its envelope digest.
- Gate contract digests use canonical JSON SHA-256 with a \`sha256:\` prefix.
- The Gate adapter verifies Genesis' original digest and computes a separate Gate payload digest; these digests are not interchangeable.
- Genesis includes a target field, while the current Gate TaskEnvelope contract does not. Target-sensitive execution must remain blocked until target is explicitly bound.
- The Genesis policy epoch is structurally validated by the adapter; comparison to the active policy epoch remains the Gate policy service's responsibility.
- Runtime Assurance uses Rust workspace crates and a distinct Principal/Capability model. It is not safe to serialize a Gate authorization directly into a Rust capability without a separately reviewed, authenticated mapping.

## Required end-to-end gate before enabling dispatch

- Signature verification with an approved trust chain and revocation policy.
- Active policy-epoch comparison.
- Explicit target binding.
- Gate authorization verification at the Runtime Assurance boundary.
- Scope equivalence tests across Genesis paths, Gate paths, and Rust capability resources.
- Evidence binding from authorization decision to execution receipt.
- CI and adversarial tests passing in all participating repositories.

Until all gates pass, the integration remains a contract-level proposal and runtime dispatch must remain disabled.
