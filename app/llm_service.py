"""LLM service wrapper providing caching and retry/backoff around LLMClient.

This wrapper uses `cachetools.TTLCache` for an in-memory TTL cache and
`tenacity` for retries with exponential backoff. Both are optional
dependencies; the code raises clear errors if they're missing.
"""
from typing import Optional
import hashlib
import json
import logging
import os
import time

from .llm import LLMClient

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self, llm_client: Optional[LLMClient] = None, *, cache_ttl: int = None, cache_maxsize: int = None, retries: int = None):
        self.llm = llm_client or LLMClient()
        # Defaults can be overridden via environment vars for production tuning
        cache_ttl = cache_ttl or int(os.environ.get("LLM_CACHE_TTL", 3600))
        cache_maxsize = cache_maxsize or int(os.environ.get("LLM_CACHE_MAXSIZE", 1024))
        retries = retries or int(os.environ.get("LLM_RETRIES", 3))

        # Initialize TTL cache (requires cachetools)
        try:
            from cachetools import TTLCache

            self.cache = TTLCache(maxsize=cache_maxsize, ttl=cache_ttl)
        except Exception:
            # Fallback to a minimal dict-based cache without TTL if cachetools not installed
            logger.warning("cachetools not installed, falling back to in-memory dict cache without TTL")
            self.cache = {}

        # tenacity for retry/backoff (we'll use Retrying to get hooks)
        try:
            from tenacity import Retrying, stop_after_attempt, wait_exponential, retry_if_exception_type

            self._tenacity = {
                "Retrying": Retrying,
                "stop_after_attempt": stop_after_attempt,
                "wait_exponential": wait_exponential,
                "retry_if_exception_type": retry_if_exception_type,
            }
        except Exception:
            self._tenacity = None
            logger.warning("tenacity not installed, retries will be performed with a simple loop")

        self.retries = retries

        # Prometheus metrics (optional)
        self.metrics_enabled = os.environ.get("METRICS_ENABLED", "true").lower() in ("1", "true", "yes")
        self.metrics_port = int(os.environ.get("METRICS_PORT", 8000))
        self.cache_hit_counter = None
        self.cache_miss_counter = None
        self.retry_counter = None
        self.request_counter = None
        self.latency_histogram = None

        try:
            from prometheus_client import Counter, Histogram, start_http_server

            # Create metrics
            self.cache_hit_counter = Counter("llm_cache_hits_total", "LLM cache hits")
            self.cache_miss_counter = Counter("llm_cache_misses_total", "LLM cache misses")
            self.retry_counter = Counter("llm_retries_total", "LLM retry attempts")
            self.request_counter = Counter("llm_requests_total", "LLM requests total")
            self.latency_histogram = Histogram("llm_request_latency_seconds", "LLM request latency seconds")

            if self.metrics_enabled:
                try:
                    start_http_server(self.metrics_port)
                    logger.info("Prometheus metrics server started on port %d", self.metrics_port)
                except Exception as e:
                    logger.warning("Failed to start Prometheus HTTP server: %s", e)
        except Exception:
            # Metrics are optional
            logger.info("prometheus_client not available; metrics will be disabled")

    def _cache_key(self, prompt: str, provider: Optional[str], model: Optional[str], **kwargs) -> str:
        payload = {
            "prompt": prompt,
            "provider": provider,
            "model": model,
            "kwargs": kwargs,
        }
        key_str = json.dumps(payload, sort_keys=True, default=str)
        return hashlib.sha256(key_str.encode("utf-8")).hexdigest()

    def _call_llm(self, prompt: str, provider: Optional[str], model: Optional[str], **kwargs) -> str:
        # Simple direct call to underlying client
        return self.llm.generate(prompt, provider=provider, model=model, **kwargs)

    def generate(self, prompt: str, provider: Optional[str] = None, model: Optional[str] = None, **kwargs) -> str:
        key = self._cache_key(prompt, provider, model, **kwargs)

        # Record request count
        if self.request_counter is not None:
            self.request_counter.inc()

        # Check cache (works with cachetools.TTLCache or fallback dict)
        try:
            if key in self.cache:
                if self.cache_hit_counter is not None:
                    self.cache_hit_counter.inc()
                return self.cache[key]
        except Exception:
            # Some cache implementations may raise on 'in' checks; ignore and continue
            pass

        if self.cache_miss_counter is not None:
            self.cache_miss_counter.inc()

        # Perform call with retries
        result = None
        start_time = time.time()

        if self._tenacity is not None:
            Retrying = self._tenacity["Retrying"]
            stop_after_attempt = self._tenacity["stop_after_attempt"]
            wait_exponential = self._tenacity["wait_exponential"]
            retry_if_exception_type = self._tenacity["retry_if_exception_type"]

            def _before_sleep(retry_state):
                # Increment retry counter on each retry attempt
                if self.retry_counter is not None:
                    self.retry_counter.inc()

            retrying = Retrying(stop=stop_after_attempt(self.retries), wait=wait_exponential(multiplier=1, min=1, max=10), retry=retry_if_exception_type(Exception), before_sleep=_before_sleep)

            # Use the iterator protocol for Retrying; each `attempt` is a context manager
            for attempt in retrying:
                with attempt:
                    result = self._call_llm(prompt, provider, model, **kwargs)
                    # if successful, break out — Retrying will not perform further attempts
                    break
        else:
            last_exc = None
            for attempt in range(1, max(1, self.retries) + 1):
                try:
                    result = self._call_llm(prompt, provider, model, **kwargs)
                    last_exc = None
                    break
                except Exception as e:
                    last_exc = e
                    # increment retry metric
                    if self.retry_counter is not None:
                        self.retry_counter.inc()
                    backoff = min(2 ** attempt, 10)
                    logger.warning("LLM call failed (attempt %d/%d): %s — sleeping %ss", attempt, self.retries, e, backoff)
                    time.sleep(backoff)
            if last_exc is not None and result is None:
                raise last_exc

        elapsed = time.time() - start_time
        if self.latency_histogram is not None:
            try:
                self.latency_histogram.observe(elapsed)
            except Exception:
                pass

        # Save to cache
        try:
            self.cache[key] = result
        except Exception:
            # If cache doesn't support assignment, ignore silently
            pass

        return result
