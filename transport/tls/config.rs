#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TLSTrustConfig {
    pub ca_bundle: String,
    pub trust_source: String,
    pub verification_required: bool,
}

impl TLSTrustConfig {
    pub fn required(ca_bundle: impl Into<String>, trust_source: impl Into<String>) -> Self {
        Self { ca_bundle: ca_bundle.into(), trust_source: trust_source.into(), verification_required: true }
    }
}
