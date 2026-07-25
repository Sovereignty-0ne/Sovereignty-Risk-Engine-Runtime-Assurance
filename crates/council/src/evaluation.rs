use crate::{Conflict, CouncilResult, CouncilStatus, Participant};

pub fn evaluate(
    participants: Vec<Participant>,
    status: CouncilStatus,
    confidence: f32,
    conflicts: Vec<Conflict>,
    evidence_refs: Vec<crate::EvidenceId>,
) -> CouncilResult {
    CouncilResult {
        participants: participants.into_iter().map(|item| item.id).collect(),
        status,
        confidence: confidence.clamp(0.0, 1.0),
        conflicts,
        evidence_refs,
    }
}
