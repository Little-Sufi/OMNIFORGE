"""
OMNIFORGE Plugin SDK - Exceptions.
"""

class PluginError(Exception):
    """Base exception for all plugin ecosystem errors."""
    def __init__(self, message: str, plugin_id: str = ""):
        super().__init__(message)
        self.message = message
        self.plugin_id = plugin_id


class ManifestValidationError(PluginError):
    """Raised when a plugin manifest fails schema or semantic validation."""
    pass


class PermissionViolationError(PluginError):
    """Raised when a plugin attempts an action without holding the required granted permission."""
    def __init__(self, message: str, plugin_id: str = "", missing_permission: str = ""):
        super().__init__(message, plugin_id)
        self.missing_permission = missing_permission


class PluginNotFoundError(PluginError):
    """Raised when a referenced plugin is not installed or found."""
    pass


class PluginAlreadyInstalledError(PluginError):
    """Raised when installing a plugin that already exists."""
    pass


class IncompatibleVersionError(PluginError):
    """Raised when a plugin requires a newer version of OMNIFORGE."""
    pass
