from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ResearchRole(str, Enum):
    VIEWER = "viewer"
    RESEARCHER = "researcher"
    VERIFIER = "verifier"
    OPERATOR = "operator"
    ADMIN = "admin"


@dataclass(frozen=True)
class ResearchIdentity:
    identity_id: str
    role: ResearchRole
    status: str = "active"


class AuthorizationError(PermissionError):
    pass


class ResearchAuthorizer:
    """Capability-oriented authorization boundary for research actions."""

    POLICY = {
        "viewer": {"read"},
        "researcher": {"read", "plan", "execute"},
        "verifier": {"read", "verify"},
        "operator": {"read", "plan", "execute", "verify", "operate"},
        "admin": {"read", "plan", "execute", "verify", "operate", "admin"},
    }

    def require(self, identity: ResearchIdentity, action: str) -> None:
        if identity.status != "active" or action not in self.POLICY.get(identity.role.value, set()):
            raise AuthorizationError(f"identity {identity.identity_id} is not authorized for {action}")
