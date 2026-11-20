class Unavailable(RuntimeError):
    """Missing configuration or unavailable external service; never a successful result."""

class Invalid(ValueError):
    pass

class PolicyRequired(Invalid):
    pass

class Denied(Invalid):
    pass


class LeaseLost(Denied):
    """The worker is no longer authorized to mutate an outbox delivery."""
