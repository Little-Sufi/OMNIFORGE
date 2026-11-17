"""
OMNIFORGE Universal Connector SDK - Permission Management.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Set


class PermissionScope(str, Enum):
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    ADMIN = "admin"


@dataclass
class PermissionPolicy:
    allowed_scopes: Set[PermissionScope] = field(default_factory=lambda: {PermissionScope.READ})
    require_approval_for_write: bool = True
    require_approval_for_execute: bool = True
    rate_limit_per_min: int = 120

    def can_perform(self, required_scope: PermissionScope) -> bool:
        if PermissionScope.ADMIN in self.allowed_scopes:
            return True
        return required_scope in self.allowed_scopes

    def requires_approval(self, scope: PermissionScope) -> bool:
        if scope in (PermissionScope.WRITE, PermissionScope.ADMIN) and self.require_approval_for_write:
            return True
        if scope == PermissionScope.EXECUTE and self.require_approval_for_execute:
            return True
        return False
