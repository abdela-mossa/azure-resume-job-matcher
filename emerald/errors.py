class Unavailable(RuntimeError):
    """Missing configuration or unavailable external service; never a successful result."""

class Invalid(ValueError):
    pass

class PolicyRequired(Invalid):
    pass

class Denied(Invalid):
    pass
