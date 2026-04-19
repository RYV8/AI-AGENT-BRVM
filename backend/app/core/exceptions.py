class BRVMInfrastructureError(Exception):
    """Base exception for infrastructure level failures."""


class ProviderNotConfiguredError(BRVMInfrastructureError):
    """Raised when a provider is requested without required credentials."""


class RoutingError(BRVMInfrastructureError):
    """Raised when no model can satisfy a routing request."""


class ExternalAPIError(BRVMInfrastructureError):
    """Raised when an external provider call fails."""
