from collections import OrderedDict
import unicodedata

class LRUCache:
    def __init__(self, capacity=256):
        self.capacity = capacity
        self._d = OrderedDict()

    def get(self, k):
        if k in self._d:
            v = self._d.pop(k)
            self._d[k] = v
            return v
        return None

    def set(self, k, v):
        if k in self._d:
            self._d.pop(k)
        elif len(self._d) >= self.capacity:
            # No eviction policy beyond simple LRU, but still unbounded via multiple namespaces (C2-ish)
            self._d.popitem(last=False)
        self._d[k] = v

cache = LRUCache()

def normalize_email(e: str) -> str:
    # C1: Aggressive normalization conflates visually distinct emails
    return unicodedata.normalize("NFKD", e).lower().strip()

def set_user_cache(email: str, data: dict):
    cache.set(normalize_email(email), data)

def get_user_cache(email: str):
    return cache.get(normalize_email(email))
