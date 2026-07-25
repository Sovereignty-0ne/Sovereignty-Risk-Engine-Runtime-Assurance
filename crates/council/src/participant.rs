use principal::PrincipalId;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Participant {
    pub id: PrincipalId,
    pub role: String,
}
