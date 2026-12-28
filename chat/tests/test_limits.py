from datetime import datetime, timedelta, timezone

import pytest
from chat.limits import DemoLimitReached, DemoLimits, LimitConfigError, client_ip, cors_origins_from_env, limits_from_env


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


NOON = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)


def test_per_ip_limit_stops_that_ip_only():
    limits = DemoLimits(per_ip=2, per_day=0, clock=Clock(NOON))
    limits.check("1.1.1.1")
    limits.check("1.1.1.1")
    with pytest.raises(DemoLimitReached) as caught:
        limits.check("1.1.1.1")
    assert caught.value.scope == "ip"
    limits.check("2.2.2.2")  # another IP is not affected


def test_global_limit_stops_everyone():
    limits = DemoLimits(per_ip=0, per_day=3, clock=Clock(NOON))
    for ip in ("a", "b", "c"):
        limits.check(ip)
    with pytest.raises(DemoLimitReached) as caught:
        limits.check("d")
    assert caught.value.scope == "all"


def test_rejected_turn_is_not_counted():
    limits = DemoLimits(per_ip=1, per_day=2, clock=Clock(NOON))
    limits.check("a")
    for _ in range(5):
        with pytest.raises(DemoLimitReached):
            limits.check("a")
    limits.check("b")  # the global count is 2, not 7: "b" got the second place


def test_counters_restart_on_a_new_utc_day():
    clock = Clock(NOON)
    limits = DemoLimits(per_ip=1, per_day=1, clock=clock)
    limits.check("a")
    with pytest.raises(DemoLimitReached):
        limits.check("a")
    clock.now = NOON + timedelta(hours=12)  # past midnight
    limits.check("a")


def test_retry_after_is_the_time_to_the_next_utc_midnight():
    limits = DemoLimits(per_ip=1, per_day=0, clock=Clock(NOON))
    limits.check("a")
    with pytest.raises(DemoLimitReached) as caught:
        limits.check("a")
    assert caught.value.retry_after == 12 * 3600


def test_zero_turns_a_limit_off():
    limits = DemoLimits(per_ip=0, per_day=0, clock=Clock(NOON))
    for _ in range(1000):
        limits.check("a")


def test_client_ip_reads_only_entries_the_proxy_added():
    # A caller sends "9.9.9.9"; the one trusted proxy appends the address it saw.
    assert client_ip("9.9.9.9, 3.3.3.3", "10.0.0.1", hops=1) == "3.3.3.3"
    assert client_ip("9.9.9.9, 3.3.3.3, 4.4.4.4", "10.0.0.1", hops=2) == "3.3.3.3"


def test_client_ip_falls_back_to_the_socket_address():
    assert client_ip(None, "10.0.0.1", hops=1) == "10.0.0.1"
    assert client_ip("9.9.9.9", "10.0.0.1", hops=0) == "10.0.0.1"  # header ignored
    assert client_ip("9.9.9.9", "10.0.0.1", hops=2) == "10.0.0.1"  # fewer entries than hops
    assert client_ip(None, None, hops=1) == "unknown"


def test_limits_from_env_defaults_and_values():
    limits, hops = limits_from_env({})
    assert (limits.per_ip, limits.per_day, hops) == (20, 300, 1)
    limits, hops = limits_from_env({"CHAT_LIMIT_PER_IP_DAY": "5", "CHAT_LIMIT_PER_DAY": "0", "CHAT_TRUSTED_PROXY_HOPS": "2"})
    assert (limits.per_ip, limits.per_day, hops) == (5, 0, 2)


@pytest.mark.parametrize("value", ["many", "-1", "2.5"])
def test_limits_from_env_rejects_bad_numbers_naming_the_variable(value):
    with pytest.raises(LimitConfigError, match="CHAT_LIMIT_PER_IP_DAY"):
        limits_from_env({"CHAT_LIMIT_PER_IP_DAY": value})


def test_cors_origins_from_env():
    assert cors_origins_from_env({}) == []
    assert cors_origins_from_env({"CHAT_CORS_ORIGINS": " https://a.example , https://b.example,"}) == [
        "https://a.example",
        "https://b.example",
    ]


def test_main_refuses_to_start_on_a_bad_limit_and_names_the_variable(monkeypatch, capsys):
    from chat.__main__ import main

    monkeypatch.setenv("CHAT_LIMIT_PER_DAY", "lots")
    monkeypatch.delenv("CHAT_TRACE", raising=False)
    assert main([]) == 2
    assert "CHAT_LIMIT_PER_DAY" in capsys.readouterr().err


def test_render_blueprint_holds_no_key_value():
    from pathlib import Path

    text = (Path(__file__).resolve().parents[2] / "render.yaml").read_text(encoding="utf-8")
    lines = text.splitlines()
    index = next(i for i, line in enumerate(lines) if "key: GEMINI_API_KEY" in line)
    assert lines[index + 1].strip() == "sync: false"  # asked in the dashboard, no value here
    assert "value:" not in lines[index + 1]
    assert "AIza" not in text
    assert "dockerfilePath: ./chat/Dockerfile" in text and "healthCheckPath: /health" in text
