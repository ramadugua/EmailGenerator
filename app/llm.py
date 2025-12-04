"""LLM client wrappers for multiple providers with placeholder keys.

Supports providers: openai, cohere, hf (Hugging Face transformers).
Placeholders and environment variables are used for API keys.
"""
from typing import Optional, Dict, Any
import os
import logging

logger = logging.getLogger(__name__)

class LLMClient:
    def __init__(self, default_provider: Optional[str] = None):
        self.default_provider = default_provider or os.environ.get("DEFAULT_PROVIDER", "openai")

    def generate(self, prompt: str, provider: Optional[str] = None, model: Optional[str] = None, **kwargs) -> str:
        provider = provider or self.default_provider
        model = model or kwargs.get("model")

        if provider == "openai":
            return self._generate_openai(prompt, model=model, **kwargs)
        elif provider == "cohere":
            return self._generate_cohere(prompt, model=model, **kwargs)
        elif provider == "hf":
            return self._generate_hf(prompt, model=model, **kwargs)
        else:
            raise ValueError(f"Unknown provider: {provider}")

    def _generate_openai(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        try:
            import openai
        except Exception as e:
            raise RuntimeError("openai package is not installed. Add `openai` to requirements.") from e

        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not set in environment. Put your key in .env or env variables.")

        openai.api_key = api_key
        model = model or os.environ.get("OPENAI_MODEL", "gpt-4")
        temperature = float(kwargs.get("temperature", 0.2))

        response = openai.ChatCompletion.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=kwargs.get("max_tokens", 512),
        )
        text = response.choices[0].message.content.strip()
        logger.debug("OpenAI response length=%d", len(text))
        return text

    def _generate_cohere(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        try:
            import cohere
        except Exception as e:
            raise RuntimeError("cohere package is not installed. Add `cohere` to requirements.") from e

        api_key = os.environ.get("COHERE_API_KEY")
        if not api_key:
            raise RuntimeError("COHERE_API_KEY not set in environment.")

        client = cohere.Client(api_key)
        model = model or os.environ.get("COHERE_MODEL", "command-xlarge-nightly")
        response = client.generate(
            model=model,
            prompt=prompt,
            max_tokens=kwargs.get("max_tokens", 300),
            temperature=float(kwargs.get("temperature", 0.2)),
        )
        return response.generations[0].text.strip()

    def _generate_hf(self, prompt: str, model: Optional[str] = None, **kwargs) -> str:
        try:
            from transformers import pipeline
        except Exception as e:
            raise RuntimeError("transformers package not installed. Add `transformers` to requirements.") from e

        model = model or os.environ.get("HF_MODEL", "gpt2")
        gen = pipeline("text-generation", model=model, device=-1)
        outputs = gen(prompt, max_length=kwargs.get("max_length", 256), do_sample=bool(kwargs.get("do_sample", True)), temperature=float(kwargs.get("temperature", 0.7)))
        text = outputs[0]["generated_text"]
        return text.strip()
