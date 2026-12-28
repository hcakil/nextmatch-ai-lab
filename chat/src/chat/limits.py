"""Daily demo limits: turns per client IP and turns in total, counted per UTC day."""

import os
import threading
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta, timezone

DEFAULT_PER_IP = 20
DEFAULT_PER_DAY = 300
DEFAULT_PROXY_HOPS = 1


class LimitConfigError(ValueError):
    """An environment variable for the limits is not a whole number of 0 or more."""


class DemoLimitReached(Exception):
    def __init__(self, scope: str, retry_after: int):
        super().__init__(scope)
        self.scope = scope  # "ip" or "all"
        self.retry_after = retry_after  # seconds until the next UTC midnight


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class DemoLimits:
    """Counts turns. A limit of 0 is off. The clock is a parameter so tests need no sleeping."""

    def __init__(self, per_ip: int = DEFAULT_PER_IP, per_day: int = DEFAULT_PER_DAY, clock: Callable[[], datetime] = utc_now):
        self.per_ip = per_ip
        self.per_day = per_day
        self._clock = clock
        self._lock = threading.Lock()
        self._day = clock().date()
        self._total = 0
        self._by_ip: dict[str, int] = {}

    def check(self, ip: str) -> None:
        """Count one turn for this IP and for the service, or raise without counting."""
        now = self._clock()
        with self._lock:
            if now.date() != self._day:
                self._day, self._total, self._by_ip = now.date(), 0, {}
            midnight = datetime.combine(now.date() + timedelta(days=1), datetime.min.time(), tzinfo=now.tzinfo)
            retry_after = max(1, int((midnight - now).total_seconds()))
            if self.per_day and self._total >= self.per_day:
                raise DemoLimitReached("all", retry_after)
            if self.per_ip and self._by_ip.get(ip, 0) >= self.per_ip:
                raise DemoLimitReached("ip", retry_after)
            self._total += 1
            self._by_ip[ip] = self._by_ip.get(ip, 0) + 1


def client_ip(forwarded_for: str | None, peer: str | None, hops: int) -> str:
    """The address to count. Only entries added by trusted proxies are read: `hops` from the right."""
    if hops > 0 and forwarded_for:
        entries = [part.strip() for part in forwarded_for.split(",") if part.strip()]
        if len(entries) >= hops:
            return entries[-hops]
    return peer or "unknown"


def _whole_number(env: Mapping[str, str], name: str, default: int) -> int:
    raw = env.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise LimitConfigError(f"{name} must be a whole number of 0 or more") from None
    if value < 0:
        raise LimitConfigError(f"{name} must be a whole number of 0 or more")
    return value


def limits_from_env(env: Mapping[str, str] | None = None) -> tuple[DemoLimits, int]:
    """The limits and the number of trusted proxy hops, from the environment."""
    env = os.environ if env is None else env
    limits = DemoLimits(
        per_ip=_whole_number(env, "CHAT_LIMIT_PER_IP_DAY", DEFAULT_PER_IP),
        per_day=_whole_number(env, "CHAT_LIMIT_PER_DAY", DEFAULT_PER_DAY),
    )
    return limits, _whole_number(env, "CHAT_TRUSTED_PROXY_HOPS", DEFAULT_PROXY_HOPS)


def cors_origins_from_env(env: Mapping[str, str] | None = None) -> list[str]:
    env = os.environ if env is None else env
    return [item.strip() for item in env.get("CHAT_CORS_ORIGINS", "").split(",") if item.strip()]
