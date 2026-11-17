"""
OMNIFORGE Universal Connector SDK - Exceptions.
"""

class ConnectorError(Exception):
    """Base exception for all connector-related failures."""
    def __init__(self, message: str, connector_id: str = "", status_code: int = 500):
        super().__init__(message)
        self.message = message
        self.connector_id = connector_id
        self.status_code = status_code


class AuthenticationError(ConnectorError):
    """Raised when authentication credentials are missing, invalid, or expired."""
    def __init__(self, message: str, connector_id: str = ""):
        super().__init__(message, connector_id=connector_id, status_code=401)


class PermissionDeniedError(ConnectorError):
    """Raised when connector does not have permission to execute the requested operation."""
    def __init__(self, message: str, connector_id: str = "", required_scope: str = ""):
        super().__init__(message, connector_id=connector_id, status_code=403)
        self.required_scope = required_scope


class OperationNotFoundError(ConnectorError):
    """Raised when an unrecognized operation is invoked."""
    def __init__(self, operation_id: str, connector_id: str = ""):
        super().__init__(f"Operation '{operation_id}' not found on connector '{connector_id}'", connector_id, 404)
        self.operation_id = operation_id


class RateLimitError(ConnectorError):
    """Raised when upstream API rate limits are hit."""
    def __init__(self, message: str, retry_after_sec: int = 60, connector_id: str = ""):
        super().__init__(message, connector_id=connector_id, status_code=429)
        self.retry_after_sec = retry_after_sec


class ConnectionTimeoutError(ConnectorError):
    """Raised when remote endpoint connection times out."""
    def __init__(self, message: str = "Connection timed out", connector_id: str = ""):
        super().__init__(message, connector_id=connector_id, status_code=504)
