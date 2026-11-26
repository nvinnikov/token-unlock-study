"""Helpers shared by the two weekend studies."""
import collections
import json
import random
import statistics
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

UTC = timezone.utc
HOUR = 3600000
mean = statistics.mean


def ms(d):
    return int(d.timestamp() * 1000)


def pct(x, digits=2):
    return f"{100 * x:+.{digits}f}%"


def us_close_hour(d):
    """UTC hour of the 16:00 New York close: 20 in summer time, 21 in winter time."""
    start = datetime(d.year, 3, 8, tzinfo=UTC)
    start += timedelta((6 - start.weekday()) % 7)
    end = datetime(d.year, 11, 1, tzinfo=UTC)
    end += timedelta((6 - end.weekday()) % 7)
    return 20 if start <= d < end else 21


def boot(rows, n=2000, seed=21):
    """95% interval for the mean of (cluster, value) rows, resampling whole clusters."""
    rng = random.Random(seed)
    groups = collections.defaultdict(list)
    for key, value in rows:
        groups[key].append(value)
    keys = sorted(groups)
    out = sorted(mean([v for k in rng.choices(keys, k=len(keys)) for v in groups[k]]) for _ in range(n))
    return out[n // 40], out[-n // 40 - 1]


def share_up(values):
    return f"{100 * sum(v > 0 for v in values) / len(values):.0f}%"


def get_json(url, body=None, headers=None, tries=6, context=None, missing=(400, 404)):
    """GET or POST JSON with retries. Returns None on the `missing` codes: the instrument does not exist there."""
    h = {"User-Agent": "weekend-study", "Accept": "application/json", **(headers or {})}
    data = None
    if body is not None:
        data, h["Content-Type"] = json.dumps(body).encode(), "application/json"
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            return json.load(urllib.request.urlopen(req, timeout=40, context=context))
        except urllib.error.HTTPError as e:
            if e.code in missing:
                return None
            if 400 <= e.code < 500 and e.code != 429:
                raise
            last = e
        except OSError as e:
            last = e
        time.sleep(3 * (k + 1))
    raise last
