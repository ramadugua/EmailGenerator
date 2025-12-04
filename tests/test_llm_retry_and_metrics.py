import time
from app.llm_service import LLMService


class FlakyLLM:
    """Simulate an LLM that fails N times, then succeeds."""

    def __init__(self, fail_times=2):
        self.fail_times = fail_times
        self.calls = 0

    def generate(self, prompt, provider=None, model=None, **kwargs):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("transient failure")
        return f"ok: {prompt[:20]}"


def test_retries_and_metrics_increment():
    flaky = FlakyLLM(fail_times=2)
    svc = LLMService(llm_client=flaky, cache_ttl=60, cache_maxsize=10, retries=3)

    # Access counters if available
    # Ensure a fresh metric state by not starting external HTTP server; counters are in-process
    out = svc.generate("Please write a short email", provider="openai", model="gpt-4")
    assert out.startswith("ok:"), "expected success after retries"
    # underlying calls should be fail_times + 1
    assert flaky.calls == 3

    # If metrics are available, retry_counter should be >= fail_times
    if svc.retry_counter is not None:
        # prometheus_client Counter stores value in _value (double)
        val = float(svc.retry_counter._value.get())
        assert val >= 2
