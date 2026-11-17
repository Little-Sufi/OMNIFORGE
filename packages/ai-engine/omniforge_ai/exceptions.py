from typing import Optional


class AIProviderError(Exception):
    """Base exception for all OMNIFORGE AI Provider Engine errors."""

    def __init__(self, message: str, provider_id: Optional[str] = None, status_code: Optional[int] = None):
        super().__init__(message)
        self.message = message
        self.provider_id = provider_id
        self.status_code = status_code


class AuthenticationError(AIProviderError):
    """Raised when API key is missing, invalid, or unauthorized (HTTP 401/403)."""
    pass


class RateLimitError(AIProviderError):
    """Raised when request rate limit or token quota is exhausted (HTTP 429)."""

    def __init__(self, message: str, provider_id: Optional[str] = None, retry_after_seconds: Optional[float] = None):
        super().__init__(message, provider_id=provider_id, status_code=429)
        self.retry_after_seconds = retry_after_seconds


class ContextLengthExceededError(AIProviderError):
    """Raised when input tokens exceed the target model's context window."""

    def __init__(self, message: str, context_window: int, prompt_tokens: int, provider_id: Optional[str] = None):
        super().__init__(message, provider_id=provider_id, status_code=400)
        self.context_window = context_window
        self.prompt_tokens = prompt_tokens


class ProviderUnavailableError(AIProviderError):
    """Raised when endpoint is unreachable, timed out, or returning 5xx server errors."""
    pass


class ModelNotFoundError(AIProviderError):
    """Raised when specified model ID does not exist on the provider."""
    pass


class CapabilityUnsupportedError(AIProviderError):
    """Raised when requesting capabilities (e.g., vision, tools) unsupported by target model."""
    pass


class ToolCallError(AIProviderError):
    """Raised when tool/function call payload decoding fails."""
    pass
