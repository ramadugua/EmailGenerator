import pytest
from app.email_generator import EmailGenerator

class DummyLLM:
    def generate(self, prompt, provider=None, model=None, **kwargs):
        # Return something predictable for test
        return f"DUMMY GENERATED:\n{prompt[:60]}"

def test_prompt_building_and_generation():
    gen = EmailGenerator(llm_client=DummyLLM())
    inputs = {
        "recipient_name": "Alice",
        "recipient_role": "Engineering Manager",
        "subject": "Project Update",
        "purpose": "Summarize the last sprint and request resources for next phase.",
        "tone": "Professional",
        "length": "Short",
    }
    out = gen.generate(inputs, provider="openai", model="gpt-4")
    assert out.startswith("DUMMY GENERATED")

