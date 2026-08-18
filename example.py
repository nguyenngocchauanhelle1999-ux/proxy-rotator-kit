"""Run: python example.py"""
from proxy_rotator_kit import ProxyPool

pool = ProxyPool.from_lines([
    "10.0.0.1:8000",
    "10.0.0.2:8000:user:pass",
    "http://10.0.0.3:8000",
    "# a comment line is ignored",
])

print("pool size :", len(pool))
print("rotate x4 :", [pool.rotate() for _ in range(4)])   # wraps around
print("sticky    :", pool.sticky("acc-1"), "==", pool.sticky("acc-1"))

dead = pool.rotate()
pool.mark_dead(dead, cooldown=60)
print("after kill:", dead, "-> alive:", pool.alive_pool())
