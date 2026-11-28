from typing import Dict, Tuple
from .types import CostEstimate, TokenUsage

# Pricing database: (input_cost_per_million, output_cost_per_million) in USD
MODEL_PRICING: Dict[str, Tuple[float, float]] = {
    # OpenAI
    "gpt-4o": (2.50, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "o1": (15.00, 60.00),
    "o1-mini": (3.00, 12.00),
    "o3-mini": (1.10, 4.40),
    "gpt-4-turbo": (10.00, 30.00),

    # Anthropic
    "claude-3-5-sonnet-20241022": (3.00, 15.00),
    "claude-3-5-haiku-20241022": (0.80, 4.00),
    "claude-3-opus-20240229": (15.00, 75.00),

    # Google Gemini
    "gemini-1.5-pro": (1.25, 5.00),
    "gemini-1.5-flash": (0.075, 0.30),
    "gemini-2.0-flash": (0.10, 0.40),

    # DeepSeek
    "deepseek-chat": (0.14, 0.28),
    "deepseek-reasoner": (0.55, 2.19),

    # Mistral
    "mistral-large-latest": (2.00, 6.00),
    "mistral-small-latest": (0.20, 0.60),
    "codestral-latest": (0.30, 0.90),

    # Groq (Hosted open models)
    "llama-3.3-70b-versatile": (0.59, 0.79),
    "llama-3.1-8b-instant": (0.05, 0.08),

    # Moonshot / Kimi
    "moonshot-v1-8k": (1.68, 1.68),
    "moonshot-v1-32k": (3.36, 3.36),
    "moonshot-v1-128k": (8.40, 8.40),

    # xAI
    "grok-2-1212": (2.00, 10.00),
    "grok-2-vision-1212": (2.00, 10.00),

    # Local models are always free
    "ollama": (0.0, 0.0),
    "lmstudio": (0.0, 0.0),
    "llamacpp": (0.0, 0.0),
    "vllm": (0.0, 0.0),
    "localai": (0.0, 0.0)
}


class CostEstimator:
    """Calculates dollar costs for model token consumption."""

    @staticmethod
    def estimate_cost(model_id: str, usage: TokenUsage, is_local: bool = False) -> CostEstimate:
        if is_local or ":free" in model_id.lower() or model_id.lower().startswith("pollinations/"):
            return CostEstimate(input_cost=0.0, output_cost=0.0, total_cost=0.0)

        # Normalize model identifier (e.g., 'anthropic/claude-3-5-sonnet' -> 'claude-3-5-sonnet')
        clean_id = model_id.split("/")[-1].lower()

        # Check exact or prefix match
        pricing = None
        for key, rates in MODEL_PRICING.items():
            if key in clean_id:
                pricing = rates
                break

        if not pricing:
            # Fallback default estimate for unknown cloud model ($1.00 / $3.00)
            pricing = (1.00, 3.00)

        input_rate, output_rate = pricing
        input_cost = (usage.input_tokens / 1_000_000.0) * input_rate
        output_cost = (usage.output_tokens / 1_000_000.0) * output_rate
        total_cost = input_cost + output_cost

        return CostEstimate(
            input_cost=round(input_cost, 6),
            output_cost=round(output_cost, 6),
            total_cost=round(total_cost, 6)
        )
