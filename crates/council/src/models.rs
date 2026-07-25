use principal::PrincipalId;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EvidenceId(pub String);

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CouncilStatus {
    Agreement,
    QualifiedAgreement,
    Disagreement,
    InsufficientEvidence,
    EscalationRequired,
}

#[derive(Debug, Clone, PartialEq)]
pub struct CouncilResult {
    pub participants: Vec<PrincipalId>,
    pub status: CouncilStatus,
    pub confidence: f32,
    pub conflicts: Vec<crate::Conflict>,
    pub evidence_refs: Vec<EvidenceId>,
}

impl CouncilResult {
    pub fn requires_policy_review(&self) -> bool {
        !matches!(self.status, CouncilStatus::Agreement)
            || !self.conflicts.is_empty()
    }
}
