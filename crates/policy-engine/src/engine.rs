use principal::{Capability, Principal};

use crate::AuthorizationDecision;

pub struct PolicyEngine;

impl PolicyEngine {
    pub fn authorize(
        principal: &Principal,
        capability: Capability,
    ) -> AuthorizationDecision {
        if !principal.audit_enabled {
            return AuthorizationDecision::Denied;
        }

        if capability == Capability::GenerateOutput {
            return AuthorizationDecision::HumanApprovalRequired;
        }

        if principal.has_capability(capability) {
            AuthorizationDecision::Allowed
        } else {
            AuthorizationDecision::Denied
        }
    }
}
