# Commit 24 — Council Evaluation Layer

The council crate produces attributed evaluation evidence only. It cannot authorize operations, mutate policy, write the ledger, or grant capabilities.

Council status is evidence metadata:

- Agreement
- QualifiedAgreement
- Disagreement
- InsufficientEvidence
- EscalationRequired

Policy remains the only authorization boundary. Confidence is clamped metadata, not permission. Conflicts and evidence references are preserved for independent verification.

All implementation is local/offline and provider-neutral.
