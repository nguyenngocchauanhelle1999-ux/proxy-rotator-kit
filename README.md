# proxy-rotator-kit

Pick proxies from a pool, three ways, **zero dependencies**:

- **rotate** — round-robin (each call gets the next proxy)
- **sticky** — the same key (account / session / user) always maps to the same proxy, so a session keeps one IP
- **random** — uniform random pick

Dead proxies can be quarantined for a cooldown and are skipped until they recover.

## Usage

```python
from proxy_rotator_kit import ProxyPool

# host:port  |  host:port:user:pass  |  scheme://user:pass@host:port
pool = ProxyPool.from_lines(open("proxies.txt"))

pool.rotate()                 # 'http://user:pass@host:port' (next in line)
pool.sticky("account-42")     # same account -> same proxy, every time
pool.random()

pool.mark_dead(url, cooldown=300)   # skip this one for 5 minutes
pool.alive_pool()                   # currently usable proxies
```

## Why sticky?

When each session should keep a stable IP (login sessions, per-account work), `sticky(key)` hashes the key to a proxy so the mapping is deterministic and survives restarts — while still routing around proxies that are in cooldown.

## License

MIT — see [LICENSE](LICENSE).
