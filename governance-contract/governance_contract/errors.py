class GovernanceError(Exception):
    """Base exception for governance-contract failures."""


class IllegalTransitionError(GovernanceError):
    """Raised when a transaction attempts an invalid transition."""


class AuthorizationError(GovernanceError):
    """Raised when actor or authorization context is insufficient."""


class IdempotencyConflictError(GovernanceError):
    """Raised when a key is reused with a different payload."""
