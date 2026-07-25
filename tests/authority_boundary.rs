#[cfg(test)]
mod tests {
    use orchestrator::{LocalOrchestrator, Route};
    use policy_engine::{AuthorizationDecision, PolicyEngine};
    use principal::{Capability, NetworkBoundary, Principal, PrincipalType};

    fn principal() -> Principal {
        Principal {
            id: "analysis-runtime".into(),
            principal_type: PrincipalType::AiModel,
            role: "analysis".into(),
            runtime_version: "1.0".into(),
            capabilities: vec![Capability::Analyze],
            network_boundary: NetworkBoundary::LocalOnly,
            governance_owner: "owner".into(),
            policy_authority: "policy-root".into(),
            audit_enabled: true,
        }
    }

    #[test]
    fn policy_engine_owns_authorization_decisions() {
        assert_eq!(
            PolicyEngine::authorize(&principal(), Capability::Analyze),
            AuthorizationDecision::Allowed
        );
        assert_eq!(
            PolicyEngine::authorize(&principal(), Capability::Verify),
            AuthorizationDecision::Denied
        );
    }

    #[test]
    fn output_requires_human_approval() {
        assert_eq!(
            PolicyEngine::authorize(&principal(), Capability::GenerateOutput),
            AuthorizationDecision::HumanApprovalRequired
        );
    }

    #[test]
    fn orchestrator_routes_without_authorizing() {
        assert_eq!(
            LocalOrchestrator::route(AuthorizationDecision::Denied),
            Route::Reject
        );
        assert_eq!(
            LocalOrchestrator::route(AuthorizationDecision::HumanApprovalRequired),
            Route::Escalate
        );
    }

    #[test]
    fn disabled_audit_fails_closed() {
        let mut value = principal();
        value.audit_enabled = false;
        assert_eq!(
            PolicyEngine::authorize(&value, Capability::Analyze),
            AuthorizationDecision::Denied
        );
    }
}
