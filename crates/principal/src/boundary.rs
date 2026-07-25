#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NetworkBoundary {
    Offline,
    LocalOnly,
    AirGappedImport,
    AuthorizedExternal,
}

impl NetworkBoundary {
    pub const fn permits_network_access(self) -> bool {
        matches!(self, Self::AuthorizedExternal)
    }
}
