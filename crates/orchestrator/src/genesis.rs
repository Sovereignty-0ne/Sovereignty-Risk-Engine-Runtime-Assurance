//! Genesis task adapter for the risk engine.
//!
//! The envelope digest is provenance metadata only. Authorization is derived
//! exclusively from the policy engine's principal/capability evaluation.
use principal::{Capability, CapabilityAction, Principal, PrincipalId};
use policy_engine::{AuthorizationDecision, AuthorizationRequest, DecisionEvidence, PolicyEngine};

use crate::{LocalOrchestrator, Route};

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct GenesisTaskRef {
    pub task_id: String,
    pub requester_id: String,
    pub intent: String,
    pub scope: String,
    pub envelope_digest: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ParallelRiskDecision {
    pub task_id: String,
    pub envelope_digest: String,
    pub evidence: DecisionEvidence,
    pub route: Route,
}

pub fn evaluate_genesis_task(
    engine: &PolicyEngine,
    principal: &Principal,
    task: &GenesisTaskRef,
) -> Result<ParallelRiskDecision, &'static str> {
    if task.task_id.trim().is_empty()
        || task.requester_id.trim().is_empty()
        || task.intent.trim().is_empty()
        || task.scope.trim().is_empty()
    {
        return Err("malformed Genesis task reference");
    }
    if task.envelope_digest.len() != 64
        || !task.envelope_digest.bytes().all(|b| b.is_ascii_hexdigit())
    {
        return Err("envelope digest must be 64 hexadecimal characters");
    }
    if principal.id.0 != task.requester_id {
        return Err("requester does not match authenticated principal");
    }

    // This request expresses the operation being evaluated. The principal
    // must already possess a matching, unexpired capability.
    let operation = Capability::new(CapabilityAction::Analyze, task.scope.clone());
    let request = AuthorizationRequest {
        principal_id: PrincipalId(task.requester_id.clone()),
        operation,
    };
    let evidence = engine.authorize(principal, &request);
    let route = LocalOrchestrator::route(evidence.decision);

    Ok(ParallelRiskDecision {
        task_id: task.task_id.clone(),
        envelope_digest: task.envelope_digest.clone(),
        evidence,
        route,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use principal::{IdentityId, NetworkBoundary, PrincipalType, Role, RuntimeVersion};

    fn principal(audit_enabled: bool, scope: &str) -> Principal {
        Principal {
            id: PrincipalId("human:test".into()),
            principal_type: PrincipalType::Human,
            role: Role("owner".into()),
            runtime_version: RuntimeVersion("test".into()),
            capabilities: vec![Capability::new(CapabilityAction::Analyze, scope)],
            network_boundary: NetworkBoundary::LocalOnly,
            governance_owner: IdentityId("human:test".into()),
            audit_enabled,
        }
    }

    fn task() -> GenesisTaskRef {
        GenesisTaskRef {
            task_id: "genesis-001".into(),
            requester_id: "human:test".into(),
            intent: "analyze repository".into(),
            scope: "repository/read".into(),
            envelope_digest: "a".repeat(64),
        }
    }

    #[test]
    fn matching_principal_capability_routes_dispatch() {
        let engine = PolicyEngine::new("parallel-12-test");
        let result = evaluate_genesis_task(&engine, &principal(true, "repository/*"), &task()).unwrap();
        assert_eq!(result.evidence.decision, AuthorizationDecision::Allowed);
        assert_eq!(result.route, Route::Dispatch);
        assert_eq!(result.envelope_digest, "a".repeat(64));
    }

    #[test]
    fn disabled_audit_fails_closed() {
        let engine = PolicyEngine::new("parallel-12-test");
        let result = evaluate_genesis_task(&engine, &principal(false, "repository/*"), &task()).unwrap();
        assert_eq!(result.evidence.decision, AuthorizationDecision::Denied);
        assert_eq!(result.route, Route::Reject);
    }

    #[test]
    fn requester_mismatch_is_rejected() {
        let engine = PolicyEngine::new("parallel-12-test");
        let mut value = task();
        value.requester_id = "human:other".into();
        assert_eq!(
            evaluate_genesis_task(&engine, &principal(true, "repository/*"), &value),
            Err("requester does not match authenticated principal")
        );
    }

    #[test]
    fn malformed_digest_is_rejected() {
        let engine = PolicyEngine::new("parallel-12-test");
        let mut value = task();
        value.envelope_digest = "not-a-digest".into();
        assert_eq!(
            evaluate_genesis_task(&engine, &principal(true, "repository/*"), &value),
            Err("envelope digest must be 64 hexadecimal characters")
        );
    }

    #[test]
    fn scope_mismatch_denies_dispatch() {
        let engine = PolicyEngine::new("parallel-12-test");
        let result = evaluate_genesis_task(&engine, &principal(true, "repository/write"), &task()).unwrap();
        assert_eq!(result.evidence.decision, AuthorizationDecision::Denied);
        assert_eq!(result.route, Route::Reject);
    }
}
