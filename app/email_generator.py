"""Email generation core logic that builds prompts and calls an LLM client."""
from typing import Dict, Any
from .llm_service import LLMService


class EmailGenerator:
    def __init__(self, llm_client: LLMService = None):
        # Use LLMService wrapper by default (provides caching + retries)
        self.llm = llm_client or LLMService()

    def _build_prompt(self, inputs: Dict[str, Any]) -> str:
        recipient_name = inputs.get("recipient_name") or ""
        recipient_role = inputs.get("recipient_role") or ""
        subject = inputs.get("subject") or ""
        purpose = inputs.get("purpose") or ""
        tone = inputs.get("tone") or "Professional"
        length = inputs.get("length") or "Medium"

        length_map = {
            "Short": "2-4 sentences",
            "Medium": "4-8 sentences",
            "Long": "8-12 sentences",
        }
        length_hint = length_map.get(length, "4-8 sentences")

        prompt = [
            "You are an AI assistant that writes professional emails.",
            f"Tone: {tone}.",
            f"Length: {length_hint}.",
        ]
        if recipient_name:
            prompt.append(f"Recipient: {recipient_name}.")
        if recipient_role:
            prompt.append(f"Recipient role/context: {recipient_role}.")
        if subject:
            prompt.append(f"Subject: {subject}.")

        prompt.append("Context and purpose:\n" + purpose)
        prompt.append(
            "Please produce a complete email including a short subject line, a greeting, a clear first paragraph stating purpose, one or two supporting paragraphs if needed, and a polite closing with signature. Keep it professional and editable."
        )

        return "\n\n".join(prompt)

    def generate(self, inputs: Dict[str, Any], provider: str = None, model: str = None, **kwargs) -> str:
        prompt = self._build_prompt(inputs)
        # Forward top-level kwargs like temperature, max_tokens etc to LLM
        return self.llm.generate(prompt, provider=provider, model=model, **kwargs)
