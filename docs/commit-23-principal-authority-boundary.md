# Commit 23 — Principal Authority Boundary

This workspace establishes the first mechanically enforced authority boundary for the Sovereignty AI Gate.

## Planes

- `principal`: identity, capabilities, and network boundary only.
- `policy-engine`: the only crate that evaluates authorization.
- `orchestrator`: routes an existing policy decision and cannot authorize.

The implementation is local/offline and has no cloud, telemetry, remote model, or hosted-service dependency.

## Invariants

- Principals cannot grant capabilities.
- The principal crate contains no authorization API.
- The policy engine fails closed when auditing is disabled.
- Output generation requires human approval in this baseline.
- The orchestrator maps decisions to routes; it does not create decisions.

Run the local checks with:

```text
cargo test --workspace
```
