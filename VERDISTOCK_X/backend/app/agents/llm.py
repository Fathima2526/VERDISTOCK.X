import httpx
from ..config import settings

async def enrich_summary(text: str) -> tuple[str, str]:
    if not settings.ollama_enabled:
        return text, "rule_based_fallback"
    prompt = (
        "Rewrite this inventory operations result as a concise business explanation. "
        "Do not invent facts, quantities, suppliers, or actions. Preserve all caveats:\n\n" + text
    )
    try:
        async with httpx.AsyncClient(timeout=35) as client:
            response = await client.post(
                f"{settings.ollama_base_url.rstrip('/')}/api/generate",
                json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
            )
            response.raise_for_status()
            result = response.json().get("response", "").strip()
            return (result or text), "ollama"
    except Exception:
        return text + "\n\nNote: Ollama was configured but unavailable; rule-based summary was used.", "rule_based_fallback"
