#[derive(Debug, Clone, PartialEq, Eq)]
pub struct EvidenceEvent {
    pub event_type: String,
    pub subject: String,
    pub payload_digest: String,
    pub previous_digest: Option<String>,
    pub timestamp: u64,
}

impl EvidenceEvent {
    pub fn new(event_type: impl Into<String>, subject: impl Into<String>, payload_digest: impl Into<String>, previous_digest: Option<String>, timestamp: u64) -> Self {
        Self { event_type: event_type.into(), subject: subject.into(), payload_digest: payload_digest.into(), previous_digest, timestamp }
    }
}
