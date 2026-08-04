# -*- coding: utf-8 -*-
"""proxy-rotator — pick proxies from a pool, three ways, with no dependencies.

* **rotate**   — round-robin across the pool (each call gets the next one).
* **sticky**   — the same key (account id, session, user) always maps to the
                 same proxy, so a session keeps one IP.
* **random**   — uniform random pick.

Dead proxies can be quarantined for a cooldown so they are skipped until they
(presumably) recover.

    from proxy_rotator_kit import ProxyPool

    pool = ProxyPool.from_lines(open("proxies.txt"))   # host:port:user:pass per line
    pool.rotate()                 # -> "http://user:pass@host:port"
    pool.sticky("account-42")     # same account -> same proxy every time
    pool.mark_dead(url, cooldown=300)
"""
from __future__ import annotations

import itertools
import random
import time
import zlib
from typing import Iterable, Iterator

__all__ = ["ProxyPool", "parse_line"]


def parse_line(line: str) -> str | None:
    """Turn a ``host:port``, ``host:port:user:pass`` or full ``scheme://…`` line
    into a proxy URL. Returns None for blanks/comments."""
    s = line.strip()
    if not s or s.startswith("#"):
        return None
    if "://" in s:
        return s
    parts = s.split(":")
    if len(parts) == 2:
        host, port = parts
        return f"http://{host}:{port}"
    if len(parts) >= 4:
        host, port, user, pw = parts[0], parts[1], parts[2], ":".join(parts[3:])
        return f"http://{user}:{pw}@{host}:{port}"
    return None


class ProxyPool:
    def __init__(self, proxies: Iterable[str]):
        self.proxies: list[str] = list(dict.fromkeys(p for p in proxies if p))  # de-dup, keep order
        if not self.proxies:
            raise ValueError("proxy pool is empty")
        self._cycle: Iterator[str] = itertools.cycle(self.proxies)
        self._dead: dict[str, float] = {}   # url -> time it may be used again

    @classmethod
    def from_lines(cls, lines: Iterable[str]) -> "ProxyPool":
        return cls(p for p in (parse_line(l) for l in lines) if p)

    # ---- health ----
    def mark_dead(self, url: str, cooldown: float = 120.0) -> None:
        self._dead[url] = time.time() + cooldown

    def _alive(self, url: str) -> bool:
        until = self._dead.get(url)
        if until is None:
            return True
        if time.time() >= until:
            self._dead.pop(url, None)
            return True
        return False

    def alive_pool(self) -> list[str]:
        return [p for p in self.proxies if self._alive(p)]

    # ---- selection ----
    def rotate(self) -> str:
        """Next live proxy in round-robin order."""
        for _ in range(len(self.proxies)):
            url = next(self._cycle)
            if self._alive(url):
                return url
        raise RuntimeError("all proxies are in cooldown")

    def sticky(self, key: str) -> str:
        """Deterministic proxy for ``key`` (same key -> same proxy). Falls
        forward to the next live proxy if the natural one is dead."""
        alive = self.alive_pool() or self.proxies
        idx = zlib.crc32(str(key).encode()) % len(alive)
        return alive[idx]

    def random(self) -> str:
        alive = self.alive_pool()
        if not alive:
            raise RuntimeError("all proxies are in cooldown")
        return random.choice(alive)

    def __len__(self) -> int:
        return len(self.proxies)
