from __future__ import annotations
import re
from typing import List, Tuple, Optional
from .types import (
    ModelCategory,
    FreeAccessClassification,
    LicenseMetadata,
)


class ModelClassifier:
    """Classifies models into authoritative categories, access types, and licensing metadata."""

    @classmethod
    def classify(
        cls,
        model_id: str,
        name: str,
        provider_id: str,
        context_window: int,
        input_cost: float,
        output_cost: float,
        supports_tools: bool,
        supports_vision: bool,
        supports_reasoning: bool,
        is_local: bool,
        description: str = "",
    ) -> Tuple[List[ModelCategory], FreeAccessClassification, str, LicenseMetadata]:
        lower_id = model_id.lower()
        lower_name = name.lower()
        lower_desc = description.lower()
        full_text = f"{lower_id} {lower_name} {lower_desc}"

        categories: List[ModelCategory] = []

        # 1. Categories Detection
        # Coding
        is_coding = any(k in full_text for k in [
            "coder", "coding", "code", "codestral", "starcoder", "deepseek-coder", "dev", "program"
        ])
        if is_coding:
            categories.append(ModelCategory.FREE_CODING)

        # Advanced Reasoning
        is_reasoning = supports_reasoning or any(k in full_text for k in [
            "reasoner", "reasoning", "r1", "o1", "o3", "thinking", "qwq", "marco-o1", "nemotron"
        ])
        if is_reasoning:
            categories.append(ModelCategory.ADVANCED_REASONING)

        # Local Open Weight
        if is_local or provider_id in ["ollama", "lmstudio", "vllm", "llamacpp"]:
            categories.append(ModelCategory.LOCAL_OPEN_WEIGHT)

        # Cybersecurity & Pen Testing & Defensive
        is_cyber = any(k in full_text for k in [
            "cyber", "security", "guard", "vuln", "pentest", "exploit", "sec", "audit", "threat"
        ])
        if is_cyber:
            categories.append(ModelCategory.CYBERSECURITY)

        is_pentest = any(k in full_text for k in [
            "pentest", "penetration", "redteam", "exploit", "cve", "recon", "attack"
        ]) or ("r1" in lower_id and "security" in lower_desc)
        if is_pentest:
            categories.append(ModelCategory.PENETRATION_TESTING)

        is_defensive = any(k in full_text for k in [
            "guard", "guardian", "prompt-guard", "defensive", "defense", "shield", "sanitize", "auditor"
        ])
        if is_defensive:
            categories.append(ModelCategory.DEFENSIVE_SECURITY)

        # Vision & Multimodal
        if supports_vision or any(k in full_text for k in ["vision", "vl", "omni", "pixtral", "llava"]):
            categories.append(ModelCategory.VISION)
            categories.append(ModelCategory.MULTIMODAL)

        # Lightweight (<= 8B or small context)
        is_light = any(k in full_text for k in ["1b", "2b", "3b", "7b", "8b", "flash-8b", "mini", "small", "nano"])
        if is_light:
            categories.append(ModelCategory.LIGHTWEIGHT)

        # Large Context (>= 64k)
        if context_window >= 65536:
            categories.append(ModelCategory.LARGE_CONTEXT)

        # Embeddings & Reranking
        is_embed = any(k in full_text for k in ["embed", "embedding", "bge", "nomic", "minilm"])
        if is_embed:
            categories.append(ModelCategory.EMBEDDING)

        is_rerank = any(k in full_text for k in ["rerank", "reranker", "cross-encoder"])
        if is_rerank:
            categories.append(ModelCategory.RERANKING)

        # Agent Compatible (tools + streaming)
        if supports_tools and not is_embed and not is_rerank:
            categories.append(ModelCategory.AGENT_COMPATIBLE)

        # Free Cloud category
        is_free_price = (input_cost == 0.0 and output_cost == 0.0)
        if (not is_local) and (is_free_price or provider_id in [
            "groq", "openrouter", "google", "sambanova", "cloudflare", "pollinations",
            "github_models", "cerebras", "huggingface", "siliconflow", "chutes",
            "deepinfra", "hyperbolic", "together", "fireworks", "electronhub", "puter", "g4f"
        ]):
            categories.append(ModelCategory.FREE_CLOUD)

        # 2. Free Access Classification
        classification, access_desc = cls._determine_access_classification(
            provider_id=provider_id,
            is_local=is_local,
            input_cost=input_cost,
            model_id=lower_id,
        )

        # 3. Licensing & Governance
        license_meta = cls._determine_license(
            model_id=lower_id,
            provider_id=provider_id,
            is_local=is_local,
        )

        return categories, classification, access_desc, license_meta

    @classmethod
    def _determine_access_classification(
        cls,
        provider_id: str,
        is_local: bool,
        input_cost: float,
        model_id: str,
    ) -> Tuple[FreeAccessClassification, str]:
        if is_local or provider_id in ["ollama", "lmstudio", "vllm", "llamacpp"]:
            return (
                FreeAccessClassification.LOCAL_INFERENCE_REQUIRED,
                "Requires local CPU/GPU hardware. Zero network dependencies, zero cloud API fees."
            )

        if ":free" in model_id:
            return (
                FreeAccessClassification.FREE_CLOUD_API,
                "Free cloud API sponsored by OpenRouter and host partners. No token fees."
            )

        if provider_id == "google":
            return (
                FreeAccessClassification.FREE_WITH_DAILY_LIMITS,
                "Google AI Studio free tier: Up to 15 RPM, 1,000,000 TPM, and 1,500 RPD for 2.0 Flash."
            )

        if provider_id == "groq":
            return (
                FreeAccessClassification.FREE_WITH_DAILY_LIMITS,
                "Groq free developer tier: Up to 30 RPM, 14,400 RPD, ultra-fast LPU inference."
            )

        if provider_id == "cloudflare":
            return (
                FreeAccessClassification.FREE_DAILY_LIMITS,
                "Cloudflare Workers AI free tier: 10,000 Neurons per day, resets every 24 hours."
            )

        if provider_id == "pollinations":
            return (
                FreeAccessClassification.FREE_CLOUD_API,
                "Pollinations AI zero-key OpenAI-compatible cloud endpoint. No API key or registration required."
            )

        if provider_id == "github_models":
            return (
                FreeAccessClassification.FREE_WITH_DAILY_LIMITS,
                "GitHub Models free developer tier using any GitHub Personal Access Token."
            )

        if provider_id == "sambanova":
            return (
                FreeAccessClassification.FREE_WITH_REGISTRATION,
                "SambaNova Fast Inference developer tier: Free upon registering an account."
            )

        if provider_id == "nvidia_nim":
            return (
                FreeAccessClassification.FREE_TRIAL,
                "Free trial: 1,000 free API trial credits upon registration. Not permanently free."
            )

        if provider_id == "cohere":
            return (
                FreeAccessClassification.FREE_TRIAL,
                "Cohere Developer Trial: Free for prototyping and testing (40 RPM). Not for commercial production."
            )

        if provider_id == "mistral" and "codestral" in model_id:
            return (
                FreeAccessClassification.FREE_WITH_REGISTRATION,
                "Mistral Codestral API free tier for development and personal research."
            )

        if provider_id in ("cerebras", "siliconflow", "chutes", "g4f", "puter"):
            return (
                FreeAccessClassification.FREE_WITH_DAILY_LIMITS
                if provider_id not in ("g4f",)
                else FreeAccessClassification.FREE_CLOUD_API,
                f"{provider_id.title()} open/free inference tier (zero or minimal registration limits)."
            )

        if provider_id in ("deepinfra", "hyperbolic", "together", "fireworks", "electronhub"):
            return (
                FreeAccessClassification.FREE_TRIAL,
                f"{provider_id.title()} developer free starter credits / open-weight serverless endpoints."
            )

        if provider_id in ["huggingface"]:
            return (
                FreeAccessClassification.FREE_WITH_REGISTRATION,
                "Hugging Face Serverless Inference API: Free for registered users with rate limits."
            )

        if input_cost == 0.0:
            return (
                FreeAccessClassification.FREE_CLOUD_API,
                "Free Cloud API endpoint with zero token charge."
            )

        if input_cost > 0.0:
            return (
                FreeAccessClassification.PAID,
                f"Commercial pay-per-token API (Est. ${input_cost:.2f} / 1M input tokens)."
            )

        return (
            FreeAccessClassification.AVAILABILITY_UNVERIFIED,
            "Endpoint availability and pricing unverified; requires connection test probe."
        )

    @classmethod
    def _determine_license(
        cls,
        model_id: str,
        provider_id: str,
        is_local: bool,
    ) -> LicenseMetadata:
        if "llama" in model_id:
            return LicenseMetadata(
                license_name="Llama 3.3 Community License",
                commercial_use_allowed=True,
                data_retention_policy="Subject to provider terms (No training on Groq/Cloudflare)",
                training_data_policy="Meta does not train on API requests; open-weight weights licensed by Meta",
                hosting_provider=provider_id.upper(),
                model_origin="Meta AI",
                required_authentication="API Key" if not is_local else "Local Hardware Only",
                license_url="https://llama.meta.com/llama3/license/"
            )

        if "qwen" in model_id:
            return LicenseMetadata(
                license_name="Apache-2.0",
                commercial_use_allowed=True,
                data_retention_policy="Provider dependent",
                training_data_policy="Permissive open source; weights freely redistributable",
                hosting_provider=provider_id.upper(),
                model_origin="Alibaba Cloud Qwen Team",
                required_authentication="API Key" if not is_local else "Local Hardware Only",
                license_url="https://www.apache.org/licenses/LICENSE-2.0"
            )

        if "deepseek" in model_id:
            return LicenseMetadata(
                license_name="MIT License",
                commercial_use_allowed=True,
                data_retention_policy="DeepSeek does not store API data for retraining; open-weight MIT",
                training_data_policy="Full open-weights and architecture paper published",
                hosting_provider=provider_id.upper(),
                model_origin="DeepSeek AI",
                required_authentication="API Key" if not is_local else "Local Hardware Only",
                license_url="https://opensource.org/licenses/MIT"
            )

        if "gemini" in model_id:
            return LicenseMetadata(
                license_name="Google Gemini API Terms of Service",
                commercial_use_allowed=True,
                data_retention_policy="Google does not use paid API data for model training; free tier may log for quality",
                training_data_policy="Google DeepMind proprietary frontier model",
                hosting_provider="Google Cloud / Google AI Studio",
                model_origin="Google DeepMind",
                required_authentication="Free API Key from aistudio.google.com",
                license_url="https://ai.google.dev/terms"
            )

        if "mistral" in model_id or "codestral" in model_id:
            return LicenseMetadata(
                license_name="Mistral Non-Production / Apache-2.0 (Variant)",
                commercial_use_allowed="codestral" not in model_id or "open" in model_id,
                data_retention_policy="Zero data retention on paid tier; ephemeral processing on free tier",
                training_data_policy="Mistral AI proprietary & open weights",
                hosting_provider=provider_id.upper(),
                model_origin="Mistral AI",
                required_authentication="Mistral API Key",
                license_url="https://mistral.ai/terms/"
            )

        # Default Open Weights / Local
        if is_local:
            return LicenseMetadata(
                license_name="Open-Weights (Apache-2.0 / MIT / Community)",
                commercial_use_allowed=True,
                data_retention_policy="100% Private (Runs locally on host hardware)",
                training_data_policy="Zero telemetry sent to any cloud server",
                hosting_provider="Local Device (Host Hardware)",
                model_origin="Open-Source AI Community",
                required_authentication="None (Localhost)",
                license_url=None
            )

        return LicenseMetadata(
            license_name="Standard Provider Terms",
            commercial_use_allowed=True,
            data_retention_policy="Refer to provider privacy statement",
            training_data_policy="Refer to provider terms of service",
            hosting_provider=provider_id.upper(),
            model_origin="Model Vendor",
            required_authentication="API Key",
            license_url=None
        )
