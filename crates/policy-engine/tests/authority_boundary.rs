#[cfg(test)]
mod tests {
    use orchestrator::{LocalOrchestrator, Route};
    use policy_engine::{AuthorizationDecision, AuthorizationRequest, PolicyEngine};
    use principal::{
        Capability, CapabilityAction, IdentityId, NetworkBoundary, Principal, PrincipalId,
        PrincipalType, Role, RuntimeVersion,
    };

    fn principal() -> Principal {
        Principal {
            id: PrincipalId("analysis-runtime".into()),
            principal_type: PrincipalType::AiModel,
            role: Role("analysis".into()),
            runtime_version: RuntimeVersion("1.0".into()),
            capabilities: vec![Capability::new(
                CapabilityAction::Analyze,
                "workspace/project-a",
            )],
            network_boundary: NetworkBoundary::LocalOnly,
            governance_owner: IdentityId("owner".into()),
            audit_enabled: true,
        }
    }

    #[test]
    fn policy_engine_emits_auditable_evidence() {
        let value = principal();
        let request = AuthorizationRequest {
            principal_id: value.id.clone(),
            operation: Capability::new(CapabilityAction::Analyze, "workspace/project-a"),
        };
        let evidence = PolicyEngine::new("1.0").authorize(&value, &request);

        assert_eq!(evidence.decision, AuthorizationDecision::Allowed);
        assert_eq!(evidence.policy_version, "1.0");
        assert_eq!(evidence.rule, "scoped-capability-match");
    }

    #[test]
    fn scope_mismatch_is_denied() {
        let value = principal();
        let request = AuthorizationRequest {
            principal_id: value.id.clone(),
            operation: Capability::new(CapabilityAction::Analyze, "workspace/project-b"),
        };
        let evidence = PolicyEngine::new("1.0").authorize(&value, &request);

        assert_eq!(evidence.decision, AuthorizationDecision::Denied);
    }

    #[test]
    fn output_requires_human_approval() {
        let value = principal();
        let request = AuthorizationRequest {
            principal_id: value.id.clone(),
            operation: Capability::new(CapabilityAction::GenerateOutput, "workspace/project-a"),
        };
        assert_eq!(
            PolicyEngine::new("1.0").authorize(&value, &request).decision,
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
}
