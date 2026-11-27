"""Custom exception hierarchy for NEXORA AI."""

class NexoraException(Exception):
    """Base exception for all Nexora application errors."""
    def __init__(self, message: str, status_code: int = 500, details: dict = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class DatabaseConnectionError(NexoraException):
    """Raised when the database connection fails."""
    def __init__(self, message: str = "Database connection error", details: dict = None):
        super().__init__(message, status_code=503, details=details)


class ResourceNotFoundError(NexoraException):
    """Raised when a requested resource is not found."""
    def __init__(self, message: str = "Resource not found", details: dict = None):
        super().__init__(message, status_code=404, details=details)


class ValidationError(NexoraException):
    """Raised when input validation fails."""
    def __init__(self, message: str = "Validation error", details: dict = None):
        super().__init__(message, status_code=422, details=details)


class AIProviderError(NexoraException):
    """Raised when an external or internal AI model call fails."""
    def __init__(self, message: str = "AI processing error", details: dict = None):
        super().__init__(message, status_code=502, details=details)


class SecurityGuardrailError(NexoraException):
    """Raised when a request violates security or guardrail policies."""
    def __init__(self, message: str = "Request blocked by safety guardrails", details: dict = None):
        super().__init__(message, status_code=400, details=details)


class AuthenticationError(NexoraException):
    """Raised when authentication credentials or token are invalid."""
    def __init__(self, message: str = "Invalid credentials or token", details: dict = None):
        super().__init__(message, status_code=401, details=details)


class AuthorizationError(NexoraException):
    """Raised when access is forbidden due to role/permission restrictions."""
    def __init__(self, message: str = "Access forbidden", details: dict = None):
        super().__init__(message, status_code=403, details=details)


class CrisisDetectedException(NexoraException):
    """Special signal exception raised when a crisis trigger is detected."""
    def __init__(self, message: str = "Crisis trigger detected", details: dict = None):
        super().__init__(message, status_code=200, details=details)
