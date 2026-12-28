# Lesson 2 · Errors, retries with backoff, and decorators

**Time:** 1.5 h · **You will be able to:** tell errors worth retrying from errors that are bugs,
retry with exponential backoff, wrap any function with a decorator, and log what happened.

---

## 1. Why this matters

Every API you extract from will fail sometimes: rate limits (HTTP 429), maintenance (503), timeouts.
A pipeline that crashes on the first hiccup pages someone at 3 a.m. A pipeline that retries
everything forever hides real bugs and can hammer a struggling service. The skill is retrying the
right errors, the right number of times, with growing waits.

## 2. The idea

1. Classify errors: **transient** (try again later: 429, 503, timeout) vs **permanent** (fix the code
   or the data: 400, 401, 404, a `KeyError`).
2. Retry transient errors a few times, waiting longer each time: 1 s, 2 s, 4 s, 8 s... (each wait is
   the previous one doubled). This is **exponential backoff**.
3. After the last attempt, fail loudly with the original error.

## 3. Step by step

### 3.1 Exceptions you define yourself

Raise a specific exception type for transient problems, so callers can catch exactly that:

```python run
class TransientError(Exception):
    """The request may succeed if we try again later."""

def classify(status_code):
    if status_code in (429, 500, 502, 503, 504):
        raise TransientError(f"HTTP {status_code}")
    if status_code >= 400:
        raise ValueError(f"HTTP {status_code}: fix the request, retrying won't help")
    return "ok"

for code in (200, 503, 404):
    try:
        print(code, classify(code))
    except TransientError as e:
        print(code, "retry later:", e)
    except ValueError as e:
        print(code, "permanent:", e)
```

<!-- result -->
```text
200 ok
503 retry later: HTTP 503
404 permanent: HTTP 404: fix the request, retrying won't help
```
<!-- /result -->

### 3.2 A retry loop, written plainly

Before decorators, the logic itself. `sleep` is passed in as an argument so tests (and this page)
don't actually wait. That trick, passing the dependency in, makes code testable.

```python run
import time

def fetch_with_retry(fetch, max_attempts=4, base_delay=1.0, sleep=time.sleep):
    for attempt in range(1, max_attempts + 1):
        try:
            return fetch()
        except TransientError as e:
            if attempt == max_attempts:
                raise                                   # give up: re-raise the original error
            delay = base_delay * 2 ** (attempt - 1)     # 1, 2, 4, ...
            print(f"attempt {attempt} failed ({e}); waiting {delay}s")
            sleep(delay)

responses = iter([TransientError("503"), TransientError("429"), {"rows": 42}])

def flaky_fetch():
    r = next(responses)
    if isinstance(r, Exception):
        raise r
    return r

print(fetch_with_retry(flaky_fetch, sleep=lambda s: None))
```

<!-- result -->
```text
attempt 1 failed (503); waiting 1.0s
attempt 2 failed (429); waiting 2.0s
{'rows': 42}
```
<!-- /result -->

The waits for `base_delay = 1` and 5 attempts:

| Attempt that failed | Wait before the next one |
|---|---|
| 1 | 1 s |
| 2 | 2 s |
| 3 | 4 s |
| 4 | 8 s |
| 5 | none: raise |

Total waiting time is 15 s. Doubling grows fast, so production code also caps the single wait (for
example at 60 s).

### 3.3 Jitter: don't retry in lockstep

If 1,000 workers fail at the same moment and all retry after exactly 1 s, 2 s, 4 s, they hit the
service together every time. Adding randomness spreads them out:

```python run
import random

random.seed(7)
base = 1.0
for attempt in range(1, 5):
    plain = base * 2 ** (attempt - 1)
    with_jitter = random.uniform(0, plain)        # "full jitter": anywhere from 0 to the plain wait
    print(f"attempt {attempt}: plain {plain:.1f}s, with jitter {with_jitter:.2f}s")
```

<!-- result -->
```text
attempt 1: plain 1.0s, with jitter 0.32s
attempt 2: plain 2.0s, with jitter 0.30s
attempt 3: plain 4.0s, with jitter 2.60s
attempt 4: plain 8.0s, with jitter 0.58s
```
<!-- /result -->

If the API sends a `Retry-After` header, wait that long instead; it knows better than your formula.

### 3.4 Decorators: add retries to any function

A decorator is a function that takes a function and returns a new function that wraps it. The `@`
line is shorthand for `fetch = log_calls(fetch)`.

```python run
import functools

def log_calls(fn):
    @functools.wraps(fn)                      # keep fn's name and docstring on the wrapper
    def wrapper(*args, **kwargs):
        print(f"calling {fn.__name__}{args}")
        result = fn(*args, **kwargs)
        print(f"{fn.__name__} returned {result}")
        return result
    return wrapper

@log_calls
def add(a, b):
    return a + b

add(2, 3)
print(add.__name__)
```

<!-- result -->
```text
calling add(2, 3)
add returned 5
add
```
<!-- /result -->

A decorator **with arguments** (like `@retry(max_attempts=3)`) needs one more layer: a function that
takes the arguments and returns the decorator.

```python run
def retry(max_attempts=3, base_delay=1.0, exceptions=(TransientError,), sleep=time.sleep):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions:
                    if attempt == max_attempts:
                        raise
                    sleep(base_delay * 2 ** (attempt - 1))
        return wrapper
    return decorator

waits = []
calls = {"n": 0}

@retry(max_attempts=3, base_delay=0.5, sleep=waits.append)
def get_page():
    calls["n"] += 1
    if calls["n"] < 3:
        raise TransientError("503")
    return "page 1"

print(get_page(), "after", calls["n"], "calls; waits:", waits)
```

<!-- result -->
```text
page 1 after 3 calls; waits: [0.5, 1.0]
```
<!-- /result -->

Read it from the outside in: `retry(...)` returns `decorator`; `decorator(get_page)` returns
`wrapper`; calling `get_page()` actually runs `wrapper()`, which calls the original in a loop. You'll
write this yourself in `pipeline_utils.retry`. In real projects the `tenacity` library does it, but
interviewers ask you to write it.

### 3.5 Never blindly retry something that isn't idempotent

Retrying a read is safe. Retrying "create order" or "charge card" can do it twice if the first call
actually succeeded but the response was lost. APIs solve this with an **idempotency key**: you send
the same unique key on every retry, and the server does the work only once. The same idea applies to
pipelines (lesson 4).

### 3.6 Logging instead of print

`print` goes nowhere useful on a cluster. `logging` adds level, time and source, and the platform
(Databricks driver logs, Azure Monitor) collects it.

```python run
import logging, sys

logging.basicConfig(stream=sys.stdout, level=logging.INFO, force=True,
                    format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("extract.orders")

log.info("fetched page %s with %d rows", "p2", 500)     # pass values as arguments, not f-strings
log.warning("retrying after %s (attempt %d of %d)", "HTTP 503", 2, 4)
try:
    {}["missing"]
except KeyError:
    log.exception("could not parse record")             # logs the traceback too
```

<!-- result -->
```text
INFO extract.orders: fetched page p2 with 500 rows
WARNING extract.orders: retrying after HTTP 503 (attempt 2 of 4)
ERROR extract.orders: could not parse record
Traceback (most recent call last):
  File "<lesson>", line 10, in <module>
KeyError: 'missing'
```
<!-- /result -->

## 4. Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `except Exception:` around the retry | bugs (KeyError, TypeError) are retried and hidden | catch only transient types |
| retrying forever | a dead dependency blocks the job for hours | cap attempts and the wait; then raise |
| `raise Exception("failed")` after retries | the original error and traceback are lost | bare `raise`, or `raise NewError(...) from e` |
| `time.sleep` hard-coded inside the function | tests take minutes | pass `sleep` in (dependency injection) |
| retrying non-idempotent calls | duplicate orders or payments | idempotency keys, or don't retry |

## 5. Recap

- Retry transient errors only, with exponential backoff, jitter and a cap; then fail loudly.
- A decorator wraps a function; a decorator with arguments is a function that returns one.
- Inject dependencies like `sleep` to make code testable.
- Log with `logging`, values as arguments, `log.exception` inside `except`.

## 6. Check yourself

1. With `base_delay = 2` and 4 attempts, what waits happen if every attempt fails?
2. Why `functools.wraps`?
3. An API returns 401 Unauthorized. Retry or not?

<details><summary>Answers</summary>

1. 2 s, 4 s and 8 s (no wait after the 4th attempt), then the error is raised.
2. Without it, the wrapped function's `__name__` and docstring become the wrapper's, which breaks
   logs, debugging and tools that look functions up by name.
3. No. Credentials are wrong or expired; retrying won't fix it. Refresh the token once if that's the
   design, otherwise fail and alert.
</details>

## 7. Practice

`exercises/pipeline_utils.py`: `retry` · `exercises/hard.py`: `extract_paginated`.
