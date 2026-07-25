#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Capability {
    ObserveEvidence,
    Analyze,
    GenerateOutput,
    Verify,
    Report,
}
