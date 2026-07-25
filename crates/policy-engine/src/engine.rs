use principal::{Capability, Principal, PrincipalId};
use std::time::{SystemTime, UNIX_EPOCH};

use crate::AuthorizationDecision;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct AuthorizationRequest {
    pub principal_id: PrincipalId,
    pub operation: Capability,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DecisionEvidence {
    pub decision: AuthorizationDecision,
    pub policy_version: String,
    pub rule: String,
    pub timestamp: u64,
}

pub struct PolicyEngine {
    policy_version: String,
}

impl PolicyEngine {
    pub fn new(policy_version: impl Into<String>) -> Self {
        Self {
            policy_version: policy_version.into(),
        }
    }

    pub fn authorize(
        &self,
        principal: &Principal,
        request: &AuthorizationRequest,
    ) -> DecisionEvidence {
        let (decision, rule) = if principal.id != request.principal_id {
            (AuthorizationDecision::Denied, "principal-mismatch")
        } else if !principal.audit_enabled {
            (AuthorizationDecision::Denied, "audit-required")
        } else if matches!(
            request.operation.action,
            principal::CapabilityAction::GenerateOutput
        ) {
            (
                AuthorizationDecision::HumanApprovalRequired,
                "human-approval-required",
            )
        } else if principal.has_capability(&request.operation) {
            (AuthorizationDecision::Allowed, "scoped-capability-match")
        } else {
            (AuthorizationDecision::Denied, "capability-or-scope-mismatch")
        };

        DecisionEvidence {
            decision,
            policy_version: self.policy_version.clone(),
            rule: rule.into(),
            timestamp: SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .expect("system time must be after Unix epoch")
                .as_secs(),
        }
    }
}
