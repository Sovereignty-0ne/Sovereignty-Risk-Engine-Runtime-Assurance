use std::time::SystemTime;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum CapabilityAction {
    ObserveEvidence,
    Analyze,
    GenerateOutput,
    Verify,
    Report,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CapabilityScope(pub String);

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Capability {
    pub action: CapabilityAction,
    pub scope: CapabilityScope,
    pub expires_at: Option<SystemTime>,
}

impl Capability {
    pub fn new(action: CapabilityAction, scope: impl Into<String>) -> Self {
        Self { action, scope: CapabilityScope(scope.into()), expires_at: None }
    }

    pub fn with_expiry(mut self, expires_at: SystemTime) -> Self {
        self.expires_at = Some(expires_at);
        self
    }

    pub fn allows(&self, requested: &Self, now: SystemTime) -> bool {
        self.action == requested.action
            && scope_allows(&self.scope.0, &requested.scope.0)
            && self.expires_at.map(|expiry| now < expiry).unwrap_or(true)
    }
}

fn scope_allows(granted: &str, requested: &str) -> bool {
    granted == "*"
        || granted == requested
        || (granted.ends_with("/*") && requested.starts_with(granted.trim_end_matches('*')))
}
