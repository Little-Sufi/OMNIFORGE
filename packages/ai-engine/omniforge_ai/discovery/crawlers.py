from __future__ import annotations
import asyncio
import logging
from typing import List, Dict, Any, Optional
import httpx

from .types import DiscoveredModel, ModelCategory, FreeAccessClassification
from ..types import ModelAvailabilityStatus
from .classifier import ModelClassifier

logger = logging.getLogger("omniforge.discovery.crawlers")


class BaseProviderCrawler:
    """Base class for all provider model discovery crawlers."""
    provider_id: str
    provider_name: str
    is_local: bool = False

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        raise NotImplementedError


class OpenRouterCrawler(BaseProviderCrawler):
    provider_id = "openrouter"
    provider_name = "OpenRouter"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        url = "https://openrouter.ai/api/v1/models"
        headers = {"User-Agent": "OMNIFORGE-Discovery-Engine/1.0"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        models: List[DiscoveredModel] = []
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                res = await client.get(url, headers=headers)
                if res.status_code == 200:
                    data = res.json().get("data", [])
                    for item in data:
                        m_id = item.get("id", "")
                        pricing = item.get("pricing", {})
                        prompt_price = float(pricing.get("prompt", "0") or 0) * 1_000_000
                        completion_price = float(pricing.get("completion", "0") or 0) * 1_000_000

                        context_length = int(item.get("context_length", 32768) or 32768)
                        desc = item.get("description", "")
                        name = item.get("name", m_id)

                        # Detect tool and multimodal capabilities from architecture/description
                        arch = item.get("architecture", {})
                        modality = arch.get("modality", "text->text")
                        supports_vision = "image" in modality or "vision" in desc.lower()
                        supports_tools = "tool" in desc.lower() or "function" in desc.lower() or "instruct" in m_id.lower()
                        supports_reasoning = "reasoning" in desc.lower() or "r1" in m_id.lower()

                        categories, classification, access_desc, license_info = ModelClassifier.classify(
                            model_id=m_id,
                            name=name,
                            provider_id=self.provider_id,
                            context_window=context_length,
                            input_cost=prompt_price,
                            output_cost=completion_price,
                            supports_tools=supports_tools,
                            supports_vision=supports_vision,
                            supports_reasoning=supports_reasoning,
                            is_local=False,
                            description=desc
                        )

                        models.append(DiscoveredModel(
                            id=m_id,
                            name=name,
                            provider_id=self.provider_id,
                            provider_name=self.provider_name,
                            description=desc,
                            categories=categories,
                            access_classification=classification,
                            access_requirements_description=access_desc,
                            context_window=context_length,
                            max_output_tokens=min(context_length, 8192),
                            input_cost_per_m=round(prompt_price, 4),
                            output_cost_per_m=round(completion_price, 4),
                            supports_tools=supports_tools,
                            supports_vision=supports_vision,
                            supports_streaming=True,
                            supports_json_schema=True,
                            supports_reasoning=supports_reasoning,
                            license_info=license_info,
                            availability_status=ModelAvailabilityStatus.DISCOVERED
                        ))
                    return models
        except Exception as e:
            logger.warning(f"Live OpenRouter query failed ({e}), using authoritative catalog fallback.")

        # Authoritative catalog fallback for top free & open models on OpenRouter
        curated_free = [
            ("meta-llama/llama-3.3-70b-instruct:free", "Llama 3.3 70B Instruct (Free)", 131072, "High-performance open weights model, fast reasoning & coding.", True, False, False),
            ("qwen/qwen-2.5-coder-32b-instruct:free", "Qwen 2.5 Coder 32B (Free)", 32768, "Alibaba's dedicated open coding powerhouse, 92+ languages.", True, False, False),
            ("deepseek/deepseek-r1:free", "DeepSeek R1 (Free)", 65536, "Open reasoning model competing with OpenAI o1, full chain of thought.", False, False, True),
            ("google/gemini-2.0-flash-exp:free", "Gemini 2.0 Flash Experimental (Free)", 1048576, "Google's 2.0 generation fast multimodal reasoning model.", True, True, True),
            ("mistralai/mistral-7b-instruct:free", "Mistral 7B Instruct (Free)", 32768, "Ultra-fast European lightweight instruction model.", True, False, False),
            ("cognitivecomputations/dolphin3.0-r1-mistral-24b:free", "Dolphin 3.0 R1 Mistral 24B (Free)", 32768, "Uncensored security and penetration testing research model.", True, False, True),
        ]
        for m_id, name, ctx, desc, tools, vision, reasoning in curated_free:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=m_id, name=name, provider_id=self.provider_id, provider_name=self.provider_name,
                description=desc, categories=cats, access_classification=cls_type,
                access_requirements_description=req_desc, context_window=ctx, max_output_tokens=8192,
                input_cost_per_m=0.0, output_cost_per_m=0.0, supports_tools=tools, supports_vision=vision,
                supports_streaming=True, supports_json_schema=True, supports_reasoning=reasoning,
                license_info=lic, availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class GoogleAIStudioCrawler(BaseProviderCrawler):
    provider_id = "google"
    provider_name = "Google AI Studio"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        models: List[DiscoveredModel] = []
        # If API key present, query live models endpoint
        if api_key:
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"
                async with httpx.AsyncClient(timeout=8.0) as client:
                    res = await client.get(url)
                    if res.status_code == 200:
                        raw_models = res.json().get("models", [])
                        for item in raw_models:
                            m_name = item.get("name", "").replace("models/", "")
                            display_name = item.get("displayName", m_name)
                            desc = item.get("description", "")
                            in_limit = item.get("inputTokenLimit", 1048576)
                            out_limit = item.get("outputTokenLimit", 8192)
                            methods = item.get("supportedGenerationMethods", [])

                            if "generateContent" not in methods:
                                continue

                            supports_vision = any(v in m_name for v in ["flash", "pro", "gemini"])
                            supports_reasoning = "thinking" in m_name or "2.0" in m_name
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_name, display_name, self.provider_id, in_limit, 0.0, 0.0,
                                True, supports_vision, supports_reasoning, False, desc
                            )
                            models.append(DiscoveredModel(
                                id=f"google/{m_name}",
                                name=display_name,
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description=desc,
                                categories=cats,
                                access_classification=cls_type,
                                access_requirements_description=req_desc,
                                context_window=in_limit,
                                max_output_tokens=out_limit,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=True,
                                supports_vision=supports_vision,
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning=supports_reasoning,
                                rate_limits={"rpm": 15, "rpd": 1500, "tpm": 1_000_000},
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.DISCOVERED
                            ))
                        if models:
                            return models
            except Exception as e:
                logger.debug(f"Google AI Studio live query error: {e}")

        # Authoritative catalog for Google AI Studio Free Tier
        official_catalog = [
            ("gemini-2.0-flash", "Gemini 2.0 Flash", 1048576, 8192, "Next-generation multimodal model with native tool use, high speed, and real-time audio/vision capabilities.", True, True, True, {"rpm": 15, "rpd": 1500, "tpm": 1_000_000}),
            ("gemini-1.5-flash", "Gemini 1.5 Flash", 1048576, 8192, "Lightweight, ultra-fast multimodal model optimized for low-latency coding and agent tasks.", True, True, False, {"rpm": 15, "rpd": 1500, "tpm": 1_000_000}),
            ("gemini-1.5-flash-8b", "Gemini 1.5 Flash 8B", 1048576, 8192, "High-efficiency 8B multimodal model for high-frequency chat, classification, and embeddings.", True, True, False, {"rpm": 15, "rpd": 1500, "tpm": 1_000_000}),
            ("gemini-1.5-pro", "Gemini 1.5 Pro", 2097152, 8192, "Google's 2M-token context champion for deep codebase analysis and complex multi-repo refactoring.", True, True, True, {"rpm": 2, "rpd": 50, "tpm": 32000}),
            ("text-embedding-004", "Text Embedding 004", 2048, 768, "State-of-the-art semantic text embedding model for code search and RAG.", False, False, False, {"rpm": 1500, "rpd": 10000}),
            ("gemma-2-9b-it", "Gemma 2 9B Instruct", 8192, 4096, "Google's open-weights model built on Gemini research, available in AI Studio and locally.", True, False, False, {"rpm": 15, "rpd": 1500}),
        ]
        for m_id, name, ctx, out_tok, desc, tools, vision, reasoning, rate_lim in official_catalog:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"google/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=out_tok,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                rate_limits=rate_lim,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class GroqCrawler(BaseProviderCrawler):
    provider_id = "groq"
    provider_name = "Groq Cloud"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        models: List[DiscoveredModel] = []
        if api_key:
            try:
                url = "https://api.groq.com/openai/v1/models"
                async with httpx.AsyncClient(timeout=6.0) as client:
                    res = await client.get(url, headers={"Authorization": f"Bearer {api_key}"})
                    if res.status_code == 200:
                        for m in res.json().get("data", []):
                            m_id = m.get("id", "")
                            ctx = m.get("context_window", 8192)
                            supports_tools = True
                            supports_reasoning = "r1" in m_id or "reason" in m_id
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_id, m_id, self.provider_id, ctx, 0.0, 0.0, supports_tools, False, supports_reasoning, False
                            )
                            models.append(DiscoveredModel(
                                id=f"groq/{m_id}",
                                name=f"Groq {m_id}",
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description=f"Ultra-low latency LPU inference on Groq ({m_id}).",
                                categories=cats,
                                access_classification=cls_type,
                                access_requirements_description=req_desc,
                                context_window=ctx,
                                max_output_tokens=8192,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=supports_tools,
                                supports_vision=False,
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning=supports_reasoning,
                                rate_limits={"rpm": 30, "rpd": 14400},
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.DISCOVERED
                            ))
                        if models:
                            return models
            except Exception as e:
                logger.debug(f"Groq live query error: {e}")

        # Authoritative Groq Free Tier catalog
        groq_catalog = [
            ("llama-3.3-70b-versatile", "Llama 3.3 70B Versatile", 128000, "Flagship 70B open model running on Groq LPUs at 300+ tokens/sec.", True, False, {"rpm": 30, "rpd": 14400}),
            ("llama-3.1-8b-instant", "Llama 3.1 8B Instant", 128000, "Blazing-fast 8B model running at 800+ tokens/sec for autocomplete and linting.", True, False, {"rpm": 30, "rpd": 14400}),
            ("deepseek-r1-distill-llama-70b", "DeepSeek R1 Distill 70B", 128000, "DeepSeek reasoning capabilities distilled into Llama 70B architecture on Groq LPUs.", False, True, {"rpm": 30, "rpd": 1000}),
            ("gemma2-9b-it", "Gemma 2 9B Instruct", 8192, "Google's 9B model optimized for high-throughput reasoning and classification.", True, False, {"rpm": 30, "rpd": 14400}),
            ("whisper-large-v3", "Whisper Large v3 (Audio)", 25000, "Automatic speech recognition and transcription with multilingual support.", False, False, {"rpm": 20, "rpd": 2000}),
        ]
        for m_id, name, ctx, desc, tools, reasoning, rate_lim in groq_catalog:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, False, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"groq/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=8192,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=False,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                rate_limits=rate_lim,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class MistralCrawler(BaseProviderCrawler):
    provider_id = "mistral"
    provider_name = "Mistral AI"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        catalog = [
            ("codestral-latest", "Codestral (Latest)", 32768, 8192, "State-of-the-art generative coding model for fill-in-the-middle, tests, and syntax.", True, False, False, 0.0),
            ("mistral-small-latest", "Mistral Small", 32768, 8192, "Fast, cost-efficient enterprise model for agent orchestration and summarization.", True, False, False, 0.0),
            ("pixtral-12b", "Pixtral 12B Multimodal", 128000, 4096, "Multimodal vision model able to analyze architectural diagrams, UI mockups, and charts.", True, True, False, 0.0),
            ("mistral-embed", "Mistral Embed", 8192, 1024, "High-dimension semantic text embedding model for codebase indexing.", False, False, False, 0.0),
        ]
        models: List[DiscoveredModel] = []
        if api_key:
            try:
                endpoint = (base_url or "https://api.mistral.ai/v1").rstrip("/")
                async with httpx.AsyncClient(timeout=8.0) as client:
                    res = await client.get(f"{endpoint}/models", headers={"Authorization": f"Bearer {api_key}"})
                    if res.status_code == 200:
                        seen = set()
                        for item in res.json().get("data", []):
                            m_id = item.get("id", "")
                            if not m_id or m_id in seen:
                                continue
                            seen.add(m_id)
                            caps = item.get("capabilities") or {}
                            vision = bool(caps.get("vision")) or "pixtral" in m_id.lower()
                            tools = bool(caps.get("function_calling", True))
                            ctx = int(item.get("max_context_length") or 32768)
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_id, item.get("name") or m_id, self.provider_id, ctx, 0.0, 0.0, tools, vision, "reasoning" in m_id.lower() or "magistral" in m_id.lower(), False
                            )
                            models.append(DiscoveredModel(
                                id=f"mistral/{m_id}",
                                name=item.get("name") or m_id,
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description=item.get("description") or "Active model associated with your Mistral API key.",
                                categories=cats,
                                access_classification=cls_type,
                                access_requirements_description=req_desc,
                                context_window=ctx,
                                max_output_tokens=8192,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=tools,
                                supports_vision=vision,
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning="reasoning" in m_id.lower() or "magistral" in m_id.lower(),
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.DISCOVERED,
                            ))
                        if models:
                            return models
            except Exception:
                pass
        for m_id, name, ctx, out_tok, desc, tools, vision, reasoning, cost in catalog:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, cost, cost, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"mistral/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=out_tok,
                input_cost_per_m=cost,
                output_cost_per_m=cost,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class CloudflareWorkersAICrawler(BaseProviderCrawler):
    provider_id = "cloudflare"
    provider_name = "Cloudflare Workers AI"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        catalog = [
            ("@cf/meta/llama-3.3-70b-instruct", "Llama 3.3 70B (Cloudflare Edge)", 131072, "Serverless edge inference on Cloudflare global network with 10k free daily neurons.", True, False, False),
            ("@cf/deepseek-ai/deepseek-r1-distill-qwen-32b", "DeepSeek R1 Distill Qwen 32B", 32768, "Edge-accelerated reasoning model running across 300+ Cloudflare data centers.", False, False, True),
            ("@cf/meta/llama-guard-3-8b", "Llama Guard 3 8B (Defensive Security)", 8192, "Input/output guardrail model for detecting prompts attacks, jailbreaks, and unsafe content.", False, False, False),
            ("@cf/baai/bge-large-en-v1.5", "BGE Large EN v1.5 Embeddings", 512, "High-density edge embeddings for sub-millisecond retrieval.", False, False, False),
        ]
        models: List[DiscoveredModel] = []
        for m_id, name, ctx, desc, tools, vision, reasoning in catalog:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"cloudflare/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=4096,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                rate_limits={"daily_neurons": 10000},
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class NvidiaNIMCrawler(BaseProviderCrawler):
    provider_id = "nvidia_nim"
    provider_name = "NVIDIA NIM"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        endpoint = (base_url or "https://integrate.api.nvidia.com/v1").rstrip("/")
        catalog = [
            ("nvidia/llama-3.3-nemotron-super-49b-v1", "NVIDIA Llama 3.3 Nemotron Super 49B", 131072, "Latest NVIDIA open-weight reasoning & agentic coding model (free NIM tier).", True, False, True),
            ("nvidia/llama-3.1-nemotron-ultra-253b-v1", "NVIDIA Llama 3.1 Nemotron Ultra 253B", 131072, "Flagship NVIDIA open-weight 253B reasoning & scientific synthesis model.", True, False, True),
            ("nvidia/llama-3.1-nemotron-nano-8b-v1", "NVIDIA Llama 3.1 Nemotron Nano 8B", 131072, "Fast lightweight NVIDIA open-weight model for low-latency coding & chat.", True, False, True),
            ("nvidia/nemotron-mini-4b-instruct", "NVIDIA Nemotron Mini 4B", 4096, "Compact edge-ready NVIDIA open-weight instruction model.", True, False, False),
            ("nvidia/llama-3.1-nemotron-70b-instruct", "NVIDIA Llama 3.1 Nemotron 70B", 131072, "NVIDIA-aligned RLHF open model optimized for reasoning & instructions.", True, False, False),
            ("nvidia/nemotron-4-340b-instruct", "NVIDIA Nemotron 4 340B", 4096, "Massive enterprise reasoning model by NVIDIA.", True, False, True),
            ("meta/llama-3.3-70b-instruct", "NVIDIA NIM Llama 3.3 70B", 131072, "NVIDIA TensorRT-LLM accelerated inference on H100/A100 clusters.", True, False, False),
            ("deepseek-ai/deepseek-r1", "NVIDIA NIM DeepSeek R1", 65536, "Hardware-optimized DeepSeek R1 reasoning on NVIDIA cloud infrastructure.", False, False, True),
            ("deepseek-ai/deepseek-v3.2", "NVIDIA NIM DeepSeek V3.2", 128000, "High-efficiency DeepSeek flagship coding & tool-calling model hosted on NVIDIA NIM.", True, False, True),
            ("qwen/qwen2.5-coder-32b-instruct", "NVIDIA NIM Qwen 2.5 Coder 32B", 32768, "Specialized agentic coding model hosted on NVIDIA NIM GPUs.", True, False, False),
            ("qwen/qwen3-coder-480b-a35b-instruct", "NVIDIA NIM Qwen3 Coder 480B", 262144, "Frontier open-weight coding MoE on NVIDIA build.nvidia.com.", True, False, False),
        ]
        seen_ids = set()
        models: List[DiscoveredModel] = []

        # Live OpenAI-compatible model catalog fetch when API key or endpoint responds
        try:
            headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get(f"{endpoint}/models", headers=headers)
                if res.status_code == 200:
                    non_chat_markers = ("embed", "rerank", "diffusion", "flux", "whisper", "parakeet", "riva", "canary", "starcoder2", "bge-", "e5-", "deplot", "kosmos", "corrdiff", "fourcastnet", "esmfold", "alphafold", "molmim", "genmol")
                    for item in res.json().get("data", []):
                        m_id = item.get("id", "")
                        if not m_id or any(x in m_id.lower() for x in non_chat_markers):
                            continue
                        seen_ids.add(m_id)
                        is_reason = any(x in m_id.lower() for x in ("r1", "nemotron", "thinking", "reason"))
                        cats, cls_type, req_desc, lic = ModelClassifier.classify(
                            m_id, f"NVIDIA NIM: {m_id}", self.provider_id, 131072, 0.0, 0.0, True, "vision" in m_id.lower() or "-vl" in m_id.lower(), is_reason, False
                        )
                        models.append(DiscoveredModel(
                            id=f"nvidia_nim/{m_id}",
                            name=m_id,
                            provider_id=self.provider_id,
                            provider_name=self.provider_name,
                            description="Live model discovered from integrate.api.nvidia.com/v1/models.",
                            categories=cats,
                            access_classification=cls_type,
                            access_requirements_description=req_desc,
                            context_window=131072,
                            max_output_tokens=8192,
                            input_cost_per_m=0.0,
                            output_cost_per_m=0.0,
                            supports_tools=True,
                            supports_vision="vision" in m_id.lower() or "-vl" in m_id.lower(),
                            supports_streaming=True,
                            supports_json_schema=True,
                            supports_reasoning=is_reason,
                            rate_limits={"free_tier": "build.nvidia.com developer key"},
                            license_info=lic,
                            availability_status=ModelAvailabilityStatus.DISCOVERED
                        ))
                    if models:
                        return models
        except Exception:
            pass

        for m_id, name, ctx, desc, tools, vision, reasoning in catalog:
            if m_id in seen_ids:
                continue
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"nvidia_nim/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=4096,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                rate_limits={"trial_credits": 1000},
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class SambaNovaCrawler(BaseProviderCrawler):
    provider_id = "sambanova"
    provider_name = "SambaNova Cloud"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        catalog = [
            ("Meta-Llama-3.3-70B-Instruct", "SambaNova Llama 3.3 70B", 131072, "Full 70B model running on SambaNova SN40L Reconfigurable Dataflow Units at 400+ tps.", True, False, False),
            ("Qwen2.5-Coder-32B-Instruct", "SambaNova Qwen 2.5 Coder 32B", 32768, "Dedicated coding architecture running with high-speed SN40L dataflow execution.", True, False, False),
        ]
        models: List[DiscoveredModel] = []
        if api_key:
            try:
                endpoint = (base_url or "https://api.sambanova.ai/v1").rstrip("/")
                async with httpx.AsyncClient(timeout=8.0) as client:
                    res = await client.get(f"{endpoint}/models", headers={"Authorization": f"Bearer {api_key}"})
                    if res.status_code == 200:
                        seen = set()
                        for item in res.json().get("data", []):
                            m_id = item.get("id", "")
                            if not m_id or m_id in seen:
                                continue
                            seen.add(m_id)
                            ctx = int(item.get("context_length") or 131072)
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_id, m_id, self.provider_id, ctx, 0.0, 0.0, True, "vision" in m_id.lower(), "r1" in m_id.lower(), False
                            )
                            models.append(DiscoveredModel(
                                id=f"sambanova/{m_id}",
                                name=m_id,
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description="Active model associated with your SambaNova API key.",
                                categories=cats,
                                access_classification=cls_type,
                                access_requirements_description=req_desc,
                                context_window=ctx,
                                max_output_tokens=8192,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=True,
                                supports_vision="vision" in m_id.lower(),
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning="r1" in m_id.lower(),
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.DISCOVERED,
                            ))
                        if models:
                            return models
            except Exception:
                pass
        for m_id, name, ctx, desc, tools, vision, reasoning in catalog:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"sambanova/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=4096,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class CohereCrawler(BaseProviderCrawler):
    provider_id = "cohere"
    provider_name = "Cohere"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        catalog = [
            ("command-r-plus-08-2024", "Cohere Command R+", 128000, "Enterprise-grade model with advanced multilingual retrieval, agent workflows, and citations.", True, False, False),
            ("rerank-v3.5", "Cohere Rerank v3.5", 4096, "State-of-the-art document and code reranker for RAG accuracy.", False, False, False),
            ("embed-english-v3.0", "Cohere Embed v3.0", 512, "Enterprise embeddings for search and semantic clustering.", False, False, False),
        ]
        models: List[DiscoveredModel] = []
        if api_key:
            try:
                endpoint = (base_url or "https://api.cohere.com/v1").rstrip("/")
                async with httpx.AsyncClient(timeout=8.0) as client:
                    res = await client.get(f"{endpoint}/models", headers={"Authorization": f"Bearer {api_key}"})
                    if res.status_code == 200:
                        seen = set()
                        for item in res.json().get("models", []):
                            m_id = item.get("name", "")
                            if not m_id or m_id in seen:
                                continue
                            seen.add(m_id)
                            ctx = int(item.get("context_length") or 128000)
                            endpoints = item.get("endpoints") or []
                            if endpoints and "chat" not in endpoints and "generate" not in endpoints:
                                continue
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_id, m_id, self.provider_id, ctx, 0.0, 0.0, True, "vision" in m_id.lower(), "reasoning" in m_id.lower(), False
                            )
                            models.append(DiscoveredModel(
                                id=f"cohere/{m_id}",
                                name=m_id,
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description="Active model associated with your Cohere API key.",
                                categories=cats,
                                access_classification=cls_type,
                                access_requirements_description=req_desc,
                                context_window=ctx,
                                max_output_tokens=4096,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=True,
                                supports_vision="vision" in m_id.lower(),
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning="reasoning" in m_id.lower(),
                                rate_limits={"rpm": 40, "trial_mode": True},
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.DISCOVERED,
                            ))
                        if models:
                            return models
            except Exception:
                pass
        for m_id, name, ctx, desc, tools, vision, reasoning in catalog:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"cohere/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=4096,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                rate_limits={"rpm": 40, "trial_mode": True},
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class HuggingFaceCrawler(BaseProviderCrawler):
    provider_id = "huggingface"
    provider_name = "Hugging Face"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        models: List[DiscoveredModel] = []
        headers = {"User-Agent": "OMNIFORGE-Discovery-Engine/1.0"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get("https://router.huggingface.co/v1/models", headers=headers)
                if res.status_code == 200:
                    for item in res.json().get("data", [])[:35]:
                        m_id = item.get("id", "")
                        if not m_id:
                            continue
                        arch = item.get("architecture") or {}
                        in_mods = arch.get("input_modalities") or ["text"]
                        supports_vision = "image" in in_mods
                        supports_reasoning = any(r in m_id.lower() for r in ["r1", "thinking", "qwq"])
                        providers_list = item.get("providers") or []
                        ctx = max([p.get("context_length", 32768) or 32768 for p in providers_list] + [32768])
                        cats, cls_type, req_desc, lic = ModelClassifier.classify(
                            m_id, m_id, self.provider_id, ctx, 0.0, 0.0, True, supports_vision, supports_reasoning, False, f"Hugging Face Router model ({m_id})."
                        )
                        models.append(DiscoveredModel(
                            id=f"huggingface/{m_id}",
                            name=m_id,
                            provider_id=self.provider_id,
                            provider_name=self.provider_name,
                            description=f"Live Hugging Face Router model ({m_id}).",
                            categories=cats,
                            access_classification=cls_type,
                            access_requirements_description=req_desc,
                            context_window=ctx,
                            max_output_tokens=min(ctx, 8192),
                            input_cost_per_m=0.0,
                            output_cost_per_m=0.0,
                            supports_tools=True,
                            supports_vision=supports_vision,
                            supports_streaming=True,
                            supports_json_schema=True,
                            supports_reasoning=supports_reasoning,
                            is_downloadable=True,
                            license_info=lic,
                            availability_status=ModelAvailabilityStatus.DISCOVERED,
                        ))
                    if models:
                        return models
        except Exception as e:
            logger.debug(f"Live HuggingFace router query failed ({e}), using catalog.")

        catalog = [
            ("Qwen/Qwen2.5-Coder-32B-Instruct", "Qwen 2.5 Coder 32B Instruct", 32768, "Leading open coding model via Hugging Face Inference Router.", True, False, False),
            ("deepseek-ai/DeepSeek-R1-Distill-Llama-8B", "DeepSeek R1 Distill Llama 8B", 131072, "Lightweight 8B reasoning model with MIT license, perfect for local or serverless deployment.", False, False, True),
            ("meta-llama/Llama-Guard-3-8B", "Llama Guard 3 8B (Defensive Security)", 8192, "Authoritative safety and defense classifier for protecting autonomous agent execution.", False, False, False),
            ("ibm-granite/granite-3.1-8b-instruct", "IBM Granite 3.1 8B Instruct", 131072, "Enterprise Apache 2.0 licensed model trained with full intellectual property indemnification.", True, False, False),
        ]
        for m_id, name, ctx, desc, tools, vision, reasoning in catalog:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"huggingface/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=4096,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                is_downloadable=True,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class PollinationsCrawler(BaseProviderCrawler):
    provider_id = "pollinations"
    provider_name = "Pollinations AI (Zero-Key)"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        models: List[DiscoveredModel] = []
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get("https://text.pollinations.ai/models", headers={"User-Agent": "OMNIFORGE/1.0"})
                if res.status_code == 200:
                    raw = res.json()
                    if isinstance(raw, list):
                        for item in raw:
                            m_id = item.get("name") or item.get("id")
                            if not m_id:
                                continue
                            desc = item.get("description", f"Free zero-key model ({m_id}) via Pollinations AI.")
                            tools = bool(item.get("tools", True))
                            vision = bool(item.get("vision", False))
                            reasoning = bool(item.get("reasoning", False))
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_id, f"Pollinations: {m_id}", self.provider_id, 65536, 0.0, 0.0,
                                tools, vision, reasoning, False, desc
                            )
                            lic.required_authentication = "None (Zero-Key Free API)"
                            models.append(DiscoveredModel(
                                id=f"pollinations/{m_id}",
                                name=f"{m_id} (Free Zero-Key)",
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description=desc,
                                categories=cats,
                                access_classification=FreeAccessClassification.FREE_CLOUD_API,
                                access_requirements_description=req_desc,
                                context_window=65536,
                                max_output_tokens=8192,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=tools,
                                supports_vision=vision,
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning=reasoning,
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.AVAILABLE,
                                health_status="online",
                            ))
                        if models:
                            return models
        except Exception as e:
            logger.debug(f"Pollinations discovery error: {e}")

        cats, cls_type, req_desc, lic = ModelClassifier.classify(
            "openai-fast", "Pollinations openai-fast", self.provider_id, 65536, 0.0, 0.0, True, False, True, False,
            "Zero-key free cloud model via Pollinations."
        )
        lic.required_authentication = "None (Zero-Key Free API)"
        models.append(DiscoveredModel(
            id="pollinations/openai-fast",
            name="openai-fast (Free Zero-Key)",
            provider_id=self.provider_id,
            provider_name=self.provider_name,
            description="Zero-key free OpenAI-compatible model via Pollinations AI.",
            categories=cats,
            access_classification=FreeAccessClassification.FREE_CLOUD_API,
            access_requirements_description=req_desc,
            context_window=65536,
            max_output_tokens=8192,
            input_cost_per_m=0.0,
            output_cost_per_m=0.0,
            supports_tools=True,
            supports_vision=False,
            supports_streaming=True,
            supports_json_schema=True,
            supports_reasoning=True,
            license_info=lic,
            availability_status=ModelAvailabilityStatus.DISCOVERED,
            health_status="untested",
        ))
        return models


class GitHubModelsCrawler(BaseProviderCrawler):
    provider_id = "github_models"
    provider_name = "GitHub Models"

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        models: List[DiscoveredModel] = []
        headers = {"User-Agent": "OMNIFORGE/1.0"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                res = await client.get("https://models.github.ai/catalog/models", headers=headers)
                if res.status_code == 200:
                    raw = res.json()
                    if isinstance(raw, list):
                        for item in raw[:30]:
                            m_id = item.get("id") or item.get("name")
                            if not m_id:
                                continue
                            friendly = item.get("name", m_id)
                            summary = item.get("summary", f"GitHub Models free tier ({m_id}).")
                            limits = item.get("limits") or {}
                            ctx = int(limits.get("max_input_tokens", 64000) or 64000)
                            out_max = int(limits.get("max_output_tokens", 4096) or 4096)
                            caps = item.get("capabilities") or []
                            supports_tools = "tool-calling" in caps or True
                            supports_reasoning = "reasoning" in caps or "r1" in m_id.lower()
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_id, friendly, self.provider_id, ctx, 0.0, 0.0,
                                supports_tools, "image" in (item.get("supported_input_modalities") or []), supports_reasoning, False, summary
                            )
                            models.append(DiscoveredModel(
                                id=f"github_models/{m_id}",
                                name=f"{friendly} (GitHub Models)",
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description=summary,
                                categories=cats,
                                access_classification=cls_type,
                                access_requirements_description=req_desc,
                                context_window=ctx,
                                max_output_tokens=out_max,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=supports_tools,
                                supports_vision="image" in (item.get("supported_input_modalities") or []),
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning=supports_reasoning,
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.DISCOVERED,
                            ))
                        if models:
                            return models
        except Exception as e:
            logger.debug(f"GitHub Models catalog query failed ({e}), using fallback.")

        fallback = [
            ("gpt-4o-mini", "GPT-4o Mini (GitHub Models)", 128000, "Fast coding and tool-use model on GitHub Models free tier.", True, True, False),
            ("DeepSeek-R1", "DeepSeek R1 (GitHub Models)", 64000, "Reasoning model hosted on GitHub Models free tier.", False, False, True),
            ("Llama-3.3-70B-Instruct", "Llama 3.3 70B Instruct (GitHub Models)", 128000, "Meta 70B open model on GitHub Models free tier.", True, False, False),
        ]
        for m_id, name, ctx, desc, tools, vision, reasoning in fallback:
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"github_models/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=4096,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED,
            ))
        return models


class OllamaLocalCrawler(BaseProviderCrawler):
    provider_id = "ollama"
    provider_name = "Ollama Local Engine"
    is_local = True

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        url = base_url or "http://localhost:11434"
        models: List[DiscoveredModel] = []
        is_live = False

        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.get(f"{url}/api/tags")
                if res.status_code == 200:
                    is_live = True
                    installed = res.json().get("models", [])
                    for item in installed:
                        tag = item.get("name", "")
                        size_bytes = item.get("size", 0)
                        details = item.get("details", {})
                        param_size = details.get("parameter_size", "Unknown")
                        quant = details.get("quantization_level", "Unknown")

                        supports_vision = any(v in tag for v in ["llava", "vision", "vl"])
                        supports_reasoning = any(r in tag for r in ["r1", "qwq", "reason"])

                        cats, cls_type, req_desc, lic = ModelClassifier.classify(
                            tag, f"Ollama: {tag}", self.provider_id, 32768, 0.0, 0.0,
                            True, supports_vision, supports_reasoning, True, f"Installed local model: {tag}"
                        )

                        models.append(DiscoveredModel(
                            id=f"ollama/{tag}",
                            name=f"{tag} (Local Installed)",
                            provider_id=self.provider_id,
                            provider_name=self.provider_name,
                            description=f"Installed locally on host hardware via Ollama. {param_size} {quant}.",
                            categories=cats,
                            access_classification=FreeAccessClassification.COMPLETELY_FREE_OPEN_WEIGHT,
                            access_requirements_description="Runs 100% locally on your CPU/GPU. No internet required.",
                            context_window=details.get("context_length", 32768) or 32768,
                            max_output_tokens=4096,
                            input_cost_per_m=0.0,
                            output_cost_per_m=0.0,
                            supports_tools=True,
                            supports_vision=supports_vision,
                            supports_streaming=True,
                            supports_json_schema=True,
                            supports_reasoning=supports_reasoning,
                            is_downloadable=True,
                            download_size_bytes=size_bytes,
                            parameter_size=param_size,
                            quantization=quant,
                            license_info=lic,
                            availability_status=ModelAvailabilityStatus.AVAILABLE,
                            health_status="online",
                        ))
        except Exception:
            is_live = False

        # Add top downloadable Ollama library models for one-click installation
        downloadable_library = [
            ("qwen2.5-coder:7b", "Qwen 2.5 Coder 7B", "7B", "4.7 GB", "Leading open-weight 7B coding model, beats many larger models on HumanEval."),
            ("qwen2.5-coder:14b", "Qwen 2.5 Coder 14B", "14B", "9.0 GB", "Balanced high-performance coding model for multi-file refactoring."),
            ("llama3.3:8b", "Llama 3.3 8B Instruct", "8B", "4.9 GB", "Meta's flagship lightweight reasoning and general software engineering model."),
            ("deepseek-r1:8b", "DeepSeek R1 8B Distill", "8B", "4.9 GB", "Local chain-of-thought mathematical and algorithmic problem solver."),
            ("deepseek-r1:14b", "DeepSeek R1 14B Distill", "14B", "9.0 GB", "Medium-weight local reasoning model for rigorous code analysis."),
            ("codellama:7b", "CodeLlama 7B", "7B", "3.8 GB", "Meta's dedicated code generation model."),
            ("nomic-embed-text", "Nomic Embed Text", "137M", "274 MB", "High-performance 8192-context embedding model for local semantic codebase search."),
        ]
        for tag, name, param_sz, size_str, desc in downloadable_library:
            # Skip if already in installed
            if any(m.id == f"ollama/{tag}" for m in models):
                continue

            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                tag, name, self.provider_id, 32768, 0.0, 0.0, True, False, "r1" in tag, True, desc
            )
            models.append(DiscoveredModel(
                id=f"ollama/{tag}",
                name=f"{name} (Downloadable)",
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=f"{desc} (Download size ~{size_str}).",
                categories=cats,
                access_classification=FreeAccessClassification.LOCAL_INFERENCE_REQUIRED,
                access_requirements_description=f"Available for download via 'ollama run {tag}'. Requires {size_str} free storage.",
                context_window=32768,
                max_output_tokens=4096,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=True,
                supports_vision=False,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning="r1" in tag,
                is_downloadable=True,
                parameter_size=param_sz,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED if is_live else ModelAvailabilityStatus.PROVIDER_OFFLINE,
                health_status="untested",
            ))
        return models


class LMStudioLocalCrawler(BaseProviderCrawler):
    provider_id = "lmstudio"
    provider_name = "LM Studio"
    is_local = True

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        url = base_url or "http://localhost:1234/v1"
        models: List[DiscoveredModel] = []
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.get(f"{url}/models")
                if res.status_code == 200:
                    for m in res.json().get("data", []):
                        m_id = m.get("id", "")
                        cats, cls_type, req_desc, lic = ModelClassifier.classify(
                            m_id, f"LM Studio: {m_id}", self.provider_id, 32768, 0.0, 0.0,
                            True, False, False, True, f"Loaded in LM Studio: {m_id}"
                        )
                        models.append(DiscoveredModel(
                            id=f"lmstudio/{m_id}",
                            name=f"{m_id} (LM Studio)",
                            provider_id=self.provider_id,
                            provider_name=self.provider_name,
                            description=f"Loaded locally in LM Studio GGUF runtime on port 1234.",
                            categories=cats,
                            access_classification=FreeAccessClassification.COMPLETELY_FREE_OPEN_WEIGHT,
                            access_requirements_description="Runs 100% locally on host hardware using llama.cpp backend in LM Studio.",
                            context_window=32768,
                            max_output_tokens=4096,
                            input_cost_per_m=0.0,
                            output_cost_per_m=0.0,
                            supports_tools=True,
                            supports_vision=False,
                            supports_streaming=True,
                            supports_json_schema=True,
                            license_info=lic,
                            availability_status=ModelAvailabilityStatus.DISCOVERED
                        ))
                    return models
        except Exception:
            pass

        # LM Studio ready placeholder when server is not currently running
        cats, cls_type, req_desc, lic = ModelClassifier.classify(
            "lmstudio-gguf", "LM Studio GGUF Server", self.provider_id, 32768, 0.0, 0.0,
            True, False, False, True, "LM Studio local OpenAI-compatible inference server."
        )
        models.append(DiscoveredModel(
            id="lmstudio/local-gguf",
            name="LM Studio Active Model",
            provider_id=self.provider_id,
            provider_name=self.provider_name,
            description="Any GGUF model loaded into LM Studio and served at http://localhost:1234/v1.",
            categories=cats,
            access_classification=FreeAccessClassification.LOCAL_INFERENCE_REQUIRED,
            access_requirements_description="Start LM Studio local server on port 1234 to connect.",
            context_window=32768,
            max_output_tokens=4096,
            input_cost_per_m=0.0,
            output_cost_per_m=0.0,
            supports_tools=True,
            supports_vision=False,
            supports_streaming=True,
            supports_json_schema=True,
            license_info=lic,
            health_status="offline"
        ))
        return models


class VLLMCrawler(BaseProviderCrawler):
    provider_id = "vllm"
    provider_name = "vLLM / llama.cpp / Custom"
    is_local = True

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        url = base_url or "http://localhost:8000/v1"
        models: List[DiscoveredModel] = []
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.get(f"{url}/models")
                if res.status_code == 200:
                    for m in res.json().get("data", []):
                        m_id = m.get("id", "")
                        cats, cls_type, req_desc, lic = ModelClassifier.classify(
                            m_id, f"vLLM: {m_id}", self.provider_id, 32768, 0.0, 0.0,
                            True, False, False, True, f"High-throughput vLLM instance: {m_id}"
                        )
                        models.append(DiscoveredModel(
                            id=f"vllm/{m_id}",
                            name=f"{m_id} (vLLM High-Throughput)",
                            provider_id=self.provider_id,
                            provider_name=self.provider_name,
                            description=f"PagedAttention high-throughput inference served on {url}.",
                            categories=cats,
                            access_classification=FreeAccessClassification.COMPLETELY_FREE_OPEN_WEIGHT,
                            access_requirements_description="Runs locally or in a private GPU container using vLLM PagedAttention engine.",
                            context_window=32768,
                            max_output_tokens=4096,
                            input_cost_per_m=0.0,
                            output_cost_per_m=0.0,
                            supports_tools=True,
                            supports_vision=False,
                            supports_streaming=True,
                            supports_json_schema=True,
                            license_info=lic,
                            availability_status=ModelAvailabilityStatus.DISCOVERED
                        ))
                    return models
        except Exception:
            pass
        return []


class OpenAICompatibleCatalogCrawler(BaseProviderCrawler):
    """Shared live + curated crawler for OpenAI-compatible free & open model endpoints."""
    default_endpoint: str = ""
    fallback_catalog: List[Tuple[str, str, int, str, bool, bool, bool]] = []

    async def crawl(self, api_key: Optional[str] = None, base_url: Optional[str] = None) -> List[DiscoveredModel]:
        endpoint = (base_url or self.default_endpoint).rstrip("/")
        models: List[DiscoveredModel] = []
        seen = set()

        if endpoint:
            try:
                headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
                async with httpx.AsyncClient(timeout=6.0) as client:
                    res = await client.get(f"{endpoint}/models", headers=headers)
                    if res.status_code == 200:
                        raw = res.json()
                        items = raw.get("data", raw if isinstance(raw, list) else [])
                        for item in items:
                            m_id = item.get("id") if isinstance(item, dict) else str(item)
                            if not m_id or m_id in seen:
                                continue
                            seen.add(m_id)
                            lower = m_id.lower()
                            is_reason = any(x in lower for x in ("r1", "reason", "qwq", "thinking"))
                            is_vision = any(x in lower for x in ("vision", "-vl", "4o", "pixtral", "gemini"))
                            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                                m_id, f"{self.provider_name}: {m_id}", self.provider_id, 131072, 0.0, 0.0, True, is_vision, is_reason, False
                            )
                            models.append(DiscoveredModel(
                                id=f"{self.provider_id}/{m_id}",
                                name=m_id,
                                provider_id=self.provider_id,
                                provider_name=self.provider_name,
                                description=f"Live endpoint model from {endpoint}/models.",
                                categories=cats,
                                access_classification=cls_type,
                                access_requirements_description=req_desc,
                                context_window=131072,
                                max_output_tokens=8192,
                                input_cost_per_m=0.0,
                                output_cost_per_m=0.0,
                                supports_tools=True,
                                supports_vision=is_vision,
                                supports_streaming=True,
                                supports_json_schema=True,
                                supports_reasoning=is_reason,
                                license_info=lic,
                                availability_status=ModelAvailabilityStatus.DISCOVERED
                            ))
                        if models:
                            return models
            except Exception:
                pass

        for m_id, name, ctx, desc, tools, vision, reasoning in self.fallback_catalog:
            if m_id in seen:
                continue
            cats, cls_type, req_desc, lic = ModelClassifier.classify(
                m_id, name, self.provider_id, ctx, 0.0, 0.0, tools, vision, reasoning, False, desc
            )
            models.append(DiscoveredModel(
                id=f"{self.provider_id}/{m_id}",
                name=name,
                provider_id=self.provider_id,
                provider_name=self.provider_name,
                description=desc,
                categories=cats,
                access_classification=cls_type,
                access_requirements_description=req_desc,
                context_window=ctx,
                max_output_tokens=8192,
                input_cost_per_m=0.0,
                output_cost_per_m=0.0,
                supports_tools=tools,
                supports_vision=vision,
                supports_streaming=True,
                supports_json_schema=True,
                supports_reasoning=reasoning,
                license_info=lic,
                availability_status=ModelAvailabilityStatus.DISCOVERED
            ))
        return models


class CerebrasCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "cerebras"
    provider_name = "Cerebras Wafer Scale"
    default_endpoint = "https://api.cerebras.ai/v1"
    fallback_catalog = [
        ("llama-3.3-70b", "Cerebras Llama 3.3 70B", 131072, "Ultra-fast wafer-scale Llama 3.3 70B inference (2000+ tps).", True, False, False),
        ("qwen-3-coder-480b", "Cerebras Qwen3 Coder 480B", 131072, "High-speed wafer-scale coding model on Cerebras Cloud.", True, False, False),
    ]


class SiliconFlowCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "siliconflow"
    provider_name = "SiliconFlow Cloud"
    default_endpoint = "https://api.siliconflow.cn/v1"
    fallback_catalog = [
        ("Qwen/Qwen2.5-Coder-32B-Instruct", "SiliconFlow Qwen 2.5 Coder 32B", 32768, "Fast open coding model via SiliconFlow OpenAI-compatible API.", True, False, False),
        ("deepseek-ai/DeepSeek-R1", "SiliconFlow DeepSeek R1", 65536, "Hosted DeepSeek R1 reasoning on SiliconFlow.", False, False, True),
        ("deepseek-ai/DeepSeek-V3", "SiliconFlow DeepSeek V3", 65536, "Flagship DeepSeek V3 tool-calling & code model.", True, False, False),
    ]


class ChutesCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "chutes"
    provider_name = "Chutes AI Serverless"
    default_endpoint = "https://llm.chutes.ai/v1"
    fallback_catalog = [
        ("deepseek-ai/DeepSeek-R1", "Chutes DeepSeek R1", 65536, "Serverless decentralized DeepSeek R1 inference via Chutes.", False, False, True),
        ("Qwen/Qwen2.5-Coder-32B-Instruct", "Chutes Qwen 2.5 Coder 32B", 32768, "Open-weight coding model hosted on Chutes AI.", True, False, False),
    ]


class DeepInfraCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "deepinfra"
    provider_name = "DeepInfra"
    default_endpoint = "https://api.deepinfra.com/v1/openai"
    fallback_catalog = [
        ("deepseek-ai/DeepSeek-V3", "DeepInfra DeepSeek V3", 65536, "Low-latency serverless DeepSeek V3 endpoint.", True, False, False),
        ("Qwen/Qwen2.5-Coder-32B-Instruct", "DeepInfra Qwen 2.5 Coder 32B", 32768, "Coding-specialized open weights hosted on DeepInfra.", True, False, False),
    ]


class HyperbolicCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "hyperbolic"
    provider_name = "Hyperbolic Cloud"
    default_endpoint = "https://api.hyperbolic.xyz/v1"
    fallback_catalog = [
        ("Qwen/Qwen2.5-Coder-32B-Instruct", "Hyperbolic Qwen 2.5 Coder 32B", 32768, "Decentralized GPU open-weight coding model.", True, False, False),
        ("deepseek-ai/DeepSeek-R1", "Hyperbolic DeepSeek R1", 65536, "Open-weight reasoning model on Hyperbolic GPUs.", False, False, True),
    ]


class TogetherCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "together"
    provider_name = "Together AI"
    default_endpoint = "https://api.together.xyz/v1"
    fallback_catalog = [
        ("meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo", "Together Llama 3.1 70B Turbo", 131072, "Fast open-weight Llama inference with starter credits.", True, False, False),
        ("Qwen/Qwen2.5-Coder-32B-Instruct", "Together Qwen 2.5 Coder 32B", 32768, "Hosted open-weight coding model on Together AI.", True, False, False),
    ]


class FireworksCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "fireworks"
    provider_name = "Fireworks AI"
    default_endpoint = "https://api.fireworks.ai/inference/v1"
    fallback_catalog = [
        ("accounts/fireworks/models/llama-v3p1-70b-instruct", "Fireworks Llama 3.1 70B", 131072, "Ultra-fast FireAttention inference on Fireworks AI.", True, False, False),
        ("accounts/fireworks/models/deepseek-r1", "Fireworks DeepSeek R1", 65536, "Hosted DeepSeek R1 on Fireworks AI.", False, False, True),
    ]


class ElectronHubCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "electronhub"
    provider_name = "ElectronHub Gateway"
    default_endpoint = "https://api.electronhub.ai/v1"
    fallback_catalog = [
        ("gpt-4o-mini", "ElectronHub GPT-4o Mini Route", 128000, "Unified OpenAI-compatible multi-model gateway.", True, True, False),
        ("deepseek-r1", "ElectronHub DeepSeek R1 Route", 65536, "Reasoning route through ElectronHub.", False, False, True),
    ]


class PuterCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "puter"
    provider_name = "Puter AI Gateway"
    default_endpoint = "https://api.puter.com/puterai/openai/v1"
    fallback_catalog = [
        ("gpt-4o-mini", "Puter GPT-4o Mini Route", 128000, "Serverless cloud LLM proxy via Puter AI.", True, True, False),
        ("claude-3-5-sonnet", "Puter Claude 3.5 Sonnet Route", 200000, "Claude routing via Puter OpenAI gateway.", True, False, False),
    ]


class G4FCrawler(OpenAICompatibleCatalogCrawler):
    provider_id = "g4f"
    provider_name = "G4F Open Gateway"
    default_endpoint = "https://g4f.space/v1"
    fallback_catalog = [
        ("gpt-4o-mini", "G4F GPT-4o Mini (No-Key Route)", 128000, "Open-source zero-key community OpenAI gateway (or local http://127.0.0.1:1337/v1).", True, False, False),
        ("deepseek-r1", "G4F DeepSeek R1 (No-Key Route)", 65536, "Open-source zero-key reasoning route via G4F.", False, False, True),
    ]
