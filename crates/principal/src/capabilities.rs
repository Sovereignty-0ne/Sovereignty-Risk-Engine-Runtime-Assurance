use std::time::{Duration, SystemTime};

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
        Self {
            action,
            scope: CapabilityScope(scope.into()),
            expires_at: None,
        }
    }

    pub fn expiring_at(
        action: CapabilityAction,
        scope: impl Into<String>,
        expires_at: SystemTime,
    ) -> Self {
        Self {
            action,
            scope: CapabilityScope(scope.into()),
            expires_at: Some(expires_at),
        }
    }

    pub fn allows(&self, requested: &Capability) -> bool {
        self.action == requested.action
            && scope_allows(&self.scope.0, &requested.scope.0)
            && self
                .expires_at
                .map(|expiry| SystemTime::now() < expiry)
                .unwrap_or(true)
    }

    pub fn expires_in(action: CapabilityAction, scope: impl Into<String>, seconds: u64) -> Self {
        Self::expiring_at(
            action,
            scope,
            SystemTime::now() + Duration::from_secs(seconds),
        )
    }
}

fn scope_allows(granted: &str, requested: &str) -> bool {
    granted == "*"
        || granted == requested
        || (granted.ends_with("/*")
            && requested.starts_with(granted.trim_end_matches("*")))
}
