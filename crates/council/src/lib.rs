#[cfg(test)]
mod tests {
    use council::{evaluate, CouncilStatus, EvidenceId, Participant};
    use principal::PrincipalId;

    fn participant(id: &str, role: &str) -> Participant {
        Participant {
            id: PrincipalId(id.into()),
            role: role.into(),
        }
    }

    #[test]
    fn council_result_is_evidence_without_approval_field() {
        let result = evaluate(
            vec![participant("analysis", "analysis")],
            CouncilStatus::QualifiedAgreement,
            1.4,
            vec![],
            vec![EvidenceId("event-1".into())],
        );

        assert_eq!(result.confidence, 1.0);
        assert!(result.requires_policy_review());
        assert_eq!(result.participants[0], PrincipalId("analysis".into()));
    }

    #[test]
    fn conflicts_require_policy_review() {
        let result = evaluate(
            vec![participant("review", "safety")],
            CouncilStatus::Agreement,
            0.9,
            vec![council::Conflict {
                topic: "scope".into(),
                participants: vec![PrincipalId("review".into())],
                description: "participants disagree on scope".into(),
            }],
            vec![],
        );

        assert!(result.requires_policy_review());
    }
}
