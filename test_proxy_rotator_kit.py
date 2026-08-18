import pytest
from proxy_rotator_kit import ProxyPool, parse_line


def test_parse_line_variants():
    assert parse_line("1.2.3.4:80") == "http://1.2.3.4:80"
    assert parse_line("1.2.3.4:80:u:p") == "http://u:p@1.2.3.4:80"
    assert parse_line("socks5://h:9050") == "socks5://h:9050"
    assert parse_line("# comment") is None and parse_line("") is None


def test_rotate_round_robin():
    p = ProxyPool(["a", "b", "c"])
    assert [p.rotate() for _ in range(4)] == ["a", "b", "c", "a"]


def test_sticky_is_deterministic():
    p = ProxyPool(["a", "b", "c", "d"])
    assert p.sticky("x") == p.sticky("x")
    # different keys can (and here do) land on different proxies
    assert len({p.sticky(str(i)) for i in range(20)}) > 1


def test_dead_is_skipped_then_recovers():
    p = ProxyPool(["a", "b"])
    p.mark_dead("a", cooldown=999)
    assert p.rotate() == "b" and p.alive_pool() == ["b"]
    p.mark_dead("a", cooldown=-1)   # already expired
    assert "a" in p.alive_pool()


def test_all_dead_raises():
    p = ProxyPool(["a"])
    p.mark_dead("a", cooldown=999)
    with pytest.raises(RuntimeError):
        p.rotate()


def test_empty_pool_rejected():
    with pytest.raises(ValueError):
        ProxyPool([])
