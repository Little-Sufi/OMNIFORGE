from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional
from ..types import ModelAvailabilityStatus, ModelVerificationRecord


class ModelCategory(str, Enum):
    FREE_CLOUD = "Free Cloud Models"
    FREE_CODING = "Free Coding Models"
    ADVANCED_REASONING = "Advanced Reasoning Models"
    LOCAL_OPEN_WEIGHT = "Local Open-Weight Models"
    CYBERSECURITY = "Cybersecurity Models"
    PENETRATION_TESTING = "Penetration Testing Research Models"
    DEFENSIVE_SECURITY = "Defensive Security Models"
    VISION = "Vision Models"
    MULTIMODAL = "Multimodal Models"
    LIGHTWEIGHT = "Lightweight Models"
    LARGE_CONTEXT = "Large Context Models"
    EMBEDDING = "Embedding Models"
    RERANKING = "Reranking Models"
    AGENT_COMPATIBLE = "Agent-Compatible Models"


class FreeAccessClassification(str, Enum):
    COMPLETELY_FREE_OPEN_WEIGHT = "Completely Free and Open Weight"
    FREE_CLOUD_API = "Free Cloud API"
    FREE_WITH_REGISTRATION = "Free with Registration"
    FREE_TRIAL = "Free Trial"
    FREE_WITH_DAILY_LIMITS = "Free with Daily Limits"
    FREE_DAILY_LIMITS = "Free with Daily Limits"
    FREE_WITH_MONTHLY_LIMITS = "Free with Monthly Limits"
    FREE_MONTHLY_LIMITS = "Free with Monthly Limits"
    LOCAL_INFERENCE_REQUIRED = "Local Inference Required"
    PAID = "Paid"
    AVAILABILITY_UNVERIFIED = "Availability Unverified"


@dataclass
class LicenseMetadata:
    license_name: str
    commercial_use_allowed: Optional[bool] = None
    data_retention_policy: Optional[str] = None
    training_data_policy: Optional[str] = None
    hosting_provider: str = "Unknown"
    model_origin: str = "Unknown"
    required_authentication: str = "API Key"
    license_url: Optional[str] = None


@dataclass
class DiscoveredModel:
    id: str
    name: str
    provider_id: str
    provider_name: str
    description: str
    categories: List[ModelCategory] = field(default_factory=list)
    access_classification: FreeAccessClassification = FreeAccessClassification.AVAILABILITY_UNVERIFIED
    access_requirements_description: str = ""
    context_window: int = 32768
    max_output_tokens: int = 4096
    input_cost_per_m: float = 0.0
    output_cost_per_m: float = 0.0
    supports_tools: bool = True
    supports_vision: bool = False
    supports_streaming: bool = True
    supports_json_schema: bool = False
    supports_reasoning: bool = False
    rate_limits: Dict[str, Any] = field(default_factory=dict)
    is_deprecated: bool = False
    is_downloadable: bool = False
    download_size_bytes: Optional[int] = None
    parameter_size: Optional[str] = None  # e.g. "7B", "70B"
    quantization: Optional[str] = None    # e.g. "Q4_K_M", "FP16"
    license_info: LicenseMetadata = field(default_factory=lambda: LicenseMetadata(license_name="Unknown"))
    availability_status: ModelAvailabilityStatus = ModelAvailabilityStatus.DISCOVERED
    is_active: bool = False
    is_loaded: bool = False
    verification_record: Optional[ModelVerificationRecord] = None
    health_status: str = "untested"      # "online", "degraded", "offline", "untested"
    latency_ms: float = 0.0
    last_verified_at: float = 0.0
    is_favorite: bool = False
    assigned_agent_roles: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        # Keep health_status synchronized with availability_status
        computed_health = "untested"
        if self.availability_status in (ModelAvailabilityStatus.AVAILABLE, ModelAvailabilityStatus.VERIFIED, ModelAvailabilityStatus.LOADED, ModelAvailabilityStatus.ACTIVE):
            computed_health = "online"
        elif self.availability_status in (ModelAvailabilityStatus.PROVIDER_OFFLINE, ModelAvailabilityStatus.UNAVAILABLE, ModelAvailabilityStatus.AUTHENTICATION_FAILED):
            computed_health = "offline"
        elif self.availability_status == ModelAvailabilityStatus.RATE_LIMITED:
            computed_health = "degraded"

        return {
            "id": self.id,
            "name": self.name,
            "provider_id": self.provider_id,
            "provider_name": self.provider_name,
            "description": self.description,
            "categories": [c.value for c in self.categories],
            "access_classification": self.access_classification.value,
            "access_requirements_description": self.access_requirements_description,
            "context_window": self.context_window,
            "max_output_tokens": self.max_output_tokens,
            "input_cost_per_m": self.input_cost_per_m,
            "output_cost_per_m": self.output_cost_per_m,
            "supports_tools": self.supports_tools,
            "supports_vision": self.supports_vision,
            "supports_streaming": self.supports_streaming,
            "supports_json_schema": self.supports_json_schema,
            "supports_reasoning": self.supports_reasoning,
            "rate_limits": self.rate_limits,
            "is_deprecated": self.is_deprecated,
            "is_downloadable": self.is_downloadable,
            "download_size_bytes": self.download_size_bytes,
            "parameter_size": self.parameter_size,
            "quantization": self.quantization,
            "license_info": {
                "license_name": self.license_info.license_name,
                "commercial_use_allowed": self.license_info.commercial_use_allowed,
                "data_retention_policy": self.license_info.data_retention_policy,
                "training_data_policy": self.license_info.training_data_policy,
                "hosting_provider": self.license_info.hosting_provider,
                "model_origin": self.license_info.model_origin,
                "required_authentication": self.license_info.required_authentication,
                "license_url": self.license_info.license_url,
            },
            "availability_status": self.availability_status.value,
            "is_active": self.is_active,
            "is_loaded": self.is_loaded,
            "verification_record": self.verification_record.to_dict() if self.verification_record else None,
            "health_status": computed_health,
            "latency_ms": self.latency_ms,
            "last_verified_at": self.last_verified_at,
            "is_favorite": self.is_favorite,
            "assigned_agent_roles": self.assigned_agent_roles,
        }
