import os
from typing import Any, Dict

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "mock")


class MockProvider:
    def generate(self, prompt: str, max_tokens: int = 256, **kwargs) -> Dict[str, Any]:
        # very small deterministic stub for development
        return {"text": "MOCK_RESPONSE: " + prompt[:200], "provider": "mock"}


def get_provider():
    if LLM_PROVIDER == "mock":
        return MockProvider()
    # Add adapters here (openai, ollama) later
    raise RuntimeError(f"Unsupported LLM_PROVIDER={LLM_PROVIDER}")


# Convenience function used by agents
def generate(prompt: str, max_tokens: int = 256, **kwargs) -> Dict[str, Any]:
    prov = get_provider()
    return prov.generate(prompt, max_tokens=max_tokens, **kwargs)

