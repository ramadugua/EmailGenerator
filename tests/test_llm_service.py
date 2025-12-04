import time
from app.llm_service import LLMService


class DummyLLM:
    def __init__(self):
        self.calls = 0

    def generate(self, prompt, provider=None, model=None, **kwargs):
        self.calls += 1
        # Simulate slow call
        time.sleep(0.01)
        return f"generated: {prompt[:20]}"


def test_caching_reduces_calls():
    dummy = DummyLLM()
    svc = LLMService(llm_client=dummy, cache_ttl=60, cache_maxsize=10, retries=1)
    p = "Hello world"
    out1 = svc.generate(p, provider="openai", model="gpt-4")
    out2 = svc.generate(p, provider="openai", model="gpt-4")
    assert out1 == out2
    assert dummy.calls == 1
