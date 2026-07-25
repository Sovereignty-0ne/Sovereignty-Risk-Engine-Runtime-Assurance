use principal::PrincipalId;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Conflict {
    pub topic: String,
    pub participants: Vec<PrincipalId>,
    pub description: String,
}
