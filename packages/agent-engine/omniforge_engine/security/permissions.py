"""
OMNIFORGE Security Architecture - Permission Manager & Action Authorization Gate.
"""

from __future__ import annotations

import time
import uuid
from typing import Callable, Dict, Optional
from ..types import (
    ApprovalStatus,
    CommandRiskTier,
    ExecutionMode,
    ToolApprovalRequest,
)


class PermissionDeniedError(PermissionError):
    """Raised when an action is rejected or awaits manual approval."""
    pass


class PermissionManager:
    """
    Evaluates requested actions against the active ExecutionMode.
    Issues, tracks, and validates approval tokens.
    """

    def __init__(self, mode: ExecutionMode = ExecutionMode.AUTONOMOUS):
        self.mode = mode
        self.pending_requests: Dict[str, ToolApprovalRequest] = {}
        self.approved_requests: Dict[str, ToolApprovalRequest] = {}
        # Optional asynchronous approval callback hook (for UI integration)
        self.approval_hook: Optional[Callable[[ToolApprovalRequest], None]] = None

    def set_mode(self, mode: ExecutionMode) -> None:
        self.mode = mode

    def request_authorization(
        self,
        action_type: str,
        target: str,
        description: str,
        risk_tier: CommandRiskTier = CommandRiskTier.YELLOW,
        diff_preview: Optional[str] = None,
    ) -> ToolApprovalRequest:
        """
        Evaluates whether an action can proceed automatically or requires user authorization.
        """
        req_id = f"appr_{uuid.uuid4().hex[:12]}"
        req = ToolApprovalRequest(
            request_id=req_id,
            action_type=action_type,
            target=target,
            description=description,
            risk_tier=risk_tier,
            diff_preview=diff_preview,
            created_at=time.time(),
        )

        # 0. Unrestricted Mode: Full unrestricted execution — auto-approves everything immediately
        if self.mode == ExecutionMode.UNRESTRICTED:
            req.status = ApprovalStatus.AUTO_APPROVED
            self.approved_requests[req_id] = req
            return req

        # 1. Supervised Mode: Requires approval for all mutations and yellow/red commands
        if self.mode == ExecutionMode.SUPERVISED:
            if action_type in {"file_edit", "file_delete", "file_create"} or risk_tier != CommandRiskTier.GREEN:
                req.status = ApprovalStatus.PENDING
                self.pending_requests[req_id] = req
                if self.approval_hook:
                    self.approval_hook(req)
                return req

        # 2. Autonomous Mode: Auto-approves Green and Yellow; Prompts for Red and destructive deletions
        if self.mode in {ExecutionMode.AUTONOMOUS, ExecutionMode.AIR_GAPPED}:
            if risk_tier == CommandRiskTier.RED or action_type == "file_delete":
                req.status = ApprovalStatus.PENDING
                self.pending_requests[req_id] = req
                if self.approval_hook:
                    self.approval_hook(req)
                return req

        # Auto-approved
        req.status = ApprovalStatus.AUTO_APPROVED
        self.approved_requests[req_id] = req
        return req

    def grant_approval(self, request_id: str) -> bool:
        """Grants pending request authorization."""
        if request_id in self.pending_requests:
            req = self.pending_requests.pop(request_id)
            req.status = ApprovalStatus.APPROVED
            self.approved_requests[request_id] = req
            return True
        return False

    def reject_approval(self, request_id: str) -> bool:
        """Rejects pending request authorization."""
        if request_id in self.pending_requests:
            req = self.pending_requests.pop(request_id)
            req.status = ApprovalStatus.REJECTED
            return True
        return False

    def check_authorized(self, request: ToolApprovalRequest) -> None:
        """Enforces that an action is authorized before proceeding."""
        if request.status in {ApprovalStatus.AUTO_APPROVED, ApprovalStatus.APPROVED}:
            return
        raise PermissionDeniedError(
            f"Action '{request.action_type}' on '{request.target}' is awaiting user approval (Request ID: {request.request_id})."
        )
