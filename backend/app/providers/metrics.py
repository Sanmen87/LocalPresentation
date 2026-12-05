"""Per-run telemetry sink; never store prompts, source text or reasoning."""
from contextvars import ContextVar
from time import perf_counter

sink = ContextVar('provider_metrics_sink', default=None)
stage = ContextVar('provider_metrics_stage', default='unknown')


def record(schema, attempt, started, usage, *, finish=None, cached=None, encoding=None):
    callback = sink.get()
    if callback is None: return
    seconds = round(perf_counter() - started, 3)
    completion = usage.get('completion_tokens')
    callback({'stage': stage.get(), 'schema': schema, 'attempt': attempt + 1,
              'latency_seconds': seconds, 'prompt_tokens': usage.get('prompt_tokens'),
              'completion_tokens': completion, 'total_tokens': usage.get('total_tokens'),
              'cached_prompt_tokens': (usage.get('prompt_tokens_details') or {}).get('cached_tokens', cached),
              'tokens_per_second': round(completion / seconds, 2) if completion is not None and seconds else None,
              'finish_reason': finish, 'retry': attempt > 0, **({'encoding':encoding} if encoding else {})})
