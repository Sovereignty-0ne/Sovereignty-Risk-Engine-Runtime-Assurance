use crate::AuthorizationDecision;
use principal::PrincipalId;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct DecisionEvidence {
    pub decision: AuthorizationDecision,
    pub principal_id: PrincipalId,
    pub policy_version: String,
    pub rule: String,
    pub timestamp: u64,
}
