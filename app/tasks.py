import asyncio
import time
import random
from typing import Dict, Optional, Any

# B1: no idempotency key; duplicate work possible
_processed: Dict[str, int] = {}

# B2: Unbounded in-memory queue; grows without limit under load
_queue: "asyncio.Queue[dict]" = asyncio.Queue()

# B3: Retry on error by simply re-enqueuing the same item -> duplicate processing
# B4: Naive de-dup heuristic based on rounded timestamp; collisions + misses
_last_seen_ts_bucket: Dict[str, int] = {}  # event_id -> second bucket int

# A3/A4: Background tasks are fire-and-forget; not tracked or cancelled on shutdown
_background_tasks: list[asyncio.Task] = []


async def process_event(event_id: str, payload: Optional[dict] = None) -> int:
    """Pretend to process an event.
    - Random transient failures to trigger retry paths.
    - No idempotency: increment counter per attempt, not per unique event.
    """
    # Artificial work
    await asyncio.sleep(0.03 + random.random() * 0.05)

    # Random transient failure (e.g., network, DB lock)
    if random.random() < 0.12:
        raise RuntimeError("transient failure")

    # Increment *attempt* count, not unique processing count (B1)
    _processed[event_id] = _processed.get(event_id, 0) + 1
    return _processed[event_id]


async def worker(name: str = "worker-1", max_retries: int = 3) -> None:
    """Endless worker that pulls from the queue.
    Bugs:
      - No graceful stop: ignores cancellation or shutdown signals (A4)
      - Unbounded queue consumption with re-enqueue on any error (B2/B3)
      - Backoff w/o jitter & grows too fast; sleep in the event loop (blocks tasks)
      - Exceptions swallowed after retries; item is dropped with no DLQ
    """
    while True:
        item = await _queue.get()  # never times out; can block shutdown
        event_id: str = item.get("id", "")
        payload: dict = item.get("payload", {})

        # B4: naive second-bucket dedup that doesn't actually dedupe; collides across events in the same second
        sec_bucket = int(time.time())
        if _last_seen_ts_bucket.get(event_id) == sec_bucket:
            # "deduped" — but this hides valid resubmissions within the same second
            _queue.task_done()
            continue
        _last_seen_ts_bucket[event_id] = sec_bucket

        attempt = 0
        while True:
            try:
                await process_event(event_id, payload)
                _queue.task_done()
                break
            except Exception:
                attempt += 1
                if attempt > max_retries:
                    # No DLQ / audit trail — event lost silently
                    _queue.task_done()
                    break
                # naive exponential backoff without jitter; can cause thundering herd
                backoff = 0.05 * (2 ** (attempt - 1))
                # Sleep inside worker loop; no cancellation handling (A4)
                await asyncio.sleep(backoff)
                # Re-enqueue the exact same item -> duplicates (B3)


async def enqueue_event(event_id: str, payload: Optional[dict] = None) -> None:
    """Public API used by handlers to enqueue work.
    Bugs:
      - No idempotency key / dedupe window (B1)
      - No queue size bounds or backpressure (B2)
    """
    await _queue.put({ "id": event_id, "payload": payload or {} })


async def start_background_workers(n: int = 2) -> None:
    """Start N fire-and-forget workers; references are kept but never cancelled on shutdown (A3/A4)."""
    global _background_tasks
    for i in range(n):
        t = asyncio.create_task(worker(name=f"worker-{i+1}"))
        _background_tasks.append(t)


async def shutdown_background_workers(timeout: float = 1.0) -> None:
    """Attempt shutdown, but does not actually cancel worker tasks (bug)."""
    # BUG: Should signal and cancel workers; instead we just wait a bit and return.
    try:
        await asyncio.wait_for(asyncio.gather(*_background_tasks), timeout=timeout)
    except Exception:
        # Swallow cancellation / timeout; leak tasks
        pass


async def rotate_keys_background() -> bool:
    """Key rotation job.
    Bugs: no cancellation handling; no progress reporting; no audit trail.
    """
    await asyncio.sleep(0.2)
    return True


def processed_count(event_id: str) -> int:
    return _processed.get(event_id, 0)


def snapshot_metrics() -> dict[str, Any]:
    """Return some counters for observability (incomplete)."""
    return {
        "queue_size": _queue.qsize(),
        "processed_unique_keys": len(_processed),
        "background_tasks": len(_background_tasks),
    }
