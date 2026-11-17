"""
OMNIFORGE Universal Connector SDK - Authentication Specification.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, Any
import base64


class AuthType(str, Enum):
    NONE = "none"
    API_KEY = "api_key"
    BEARER_TOKEN = "bearer_token"
    BASIC_AUTH = "basic_auth"
    OAUTH2 = "oauth2"
    AWS_SIGV4 = "aws_sigv4"
    CUSTOM_HEADER = "custom_header"


@dataclass
class AuthConfig:
    auth_type: AuthType = AuthType.NONE
    api_key: Optional[str] = None
    api_key_header_name: str = "X-API-Key"
    bearer_token: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    oauth_client_id: Optional[str] = None
    oauth_client_secret: Optional[str] = None
    oauth_access_token: Optional[str] = None
    oauth_refresh_token: Optional[str] = None
    custom_headers: Dict[str, str] = field(default_factory=dict)
    aws_access_key_id: Optional[str] = None
    aws_secret_access_key: Optional[str] = None
    aws_region: str = "us-east-1"

    def apply_to_headers(self, headers: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        out = dict(headers or {})

        if self.auth_type == AuthType.BEARER_TOKEN and self.bearer_token:
            out["Authorization"] = f"Bearer {self.bearer_token}"
        elif self.auth_type == AuthType.OAUTH2 and self.oauth_access_token:
            out["Authorization"] = f"Bearer {self.oauth_access_token}"
        elif self.auth_type == AuthType.API_KEY and self.api_key:
            out[self.api_key_header_name] = self.api_key
        elif self.auth_type == AuthType.BASIC_AUTH and self.username:
            raw = f"{self.username}:{self.password or ''}".encode()
            b64 = base64.b64encode(raw).decode()
            out["Authorization"] = f"Basic {b64}"

        for k, v in self.custom_headers.items():
            out[k] = v

        return out
