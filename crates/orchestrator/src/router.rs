use policy_engine::AuthorizationDecision;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Route {
    Dispatch,
    Reject,
    Escalate,
}

pub struct LocalOrchestrator;

impl LocalOrchestrator {
    pub fn route(decision: AuthorizationDecision) -> Route {
        match decision {
            AuthorizationDecision::Allowed => Route::Dispatch,
            AuthorizationDecision::Denied => Route::Reject,
            AuthorizationDecision::HumanApprovalRequired => Route::Escalate,
        }
    }
}
