"""Redis-backed OTP rate limits and escalating phone lock (docs/SECURITY.md §2).

Fail-closed: if Redis is unreachable the request is refused (``RateLimitBackendDown``), never
allowed through unchecked. Keys use a hash of the phone number, never the number itself.
Counters are incremented and given their TTL in ONE Lua call so a crash cannot leave a key
without expiry.
"""

import hashlib

import redis
from django.conf import settings

_INCR_WITH_TTL = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return {n, redis.call('TTL', KEYS[1])}
"""
_COOLDOWN = """
if redis.call('SET', KEYS[1], '1', 'NX', 'EX', ARGV[1]) then return 0 end
return redis.call('TTL', KEYS[1])
"""
_LOCK_ESCALATE = """
local n = redis.call('INCR', KEYS[2])
if n == 1 then redis.call('EXPIRE', KEYS[2], ARGV[3]) end
local ttl = tonumber(ARGV[1]) * (2 ^ (n - 1))
if ttl > tonumber(ARGV[2]) then ttl = tonumber(ARGV[2]) end
redis.call('SET', KEYS[1], '1', 'EX', math.floor(ttl))
return math.floor(ttl)
"""


class RateLimitBackendDown(Exception):
    pass


class Limited(Exception):
    def __init__(self, retry_after: int, reason: str):
        super().__init__(reason)
        self.retry_after = retry_after
        self.reason = reason


def _client() -> redis.Redis:
    return redis.Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)


def _h(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()[:32]


def check_request_allowed(phone_e164: str, ip: str | None) -> None:
    """Raise Limited / RateLimitBackendDown, otherwise count this request and return."""
    ph = _h(phone_e164)
    client = _client()
    try:
        lock_ttl = client.ttl(f"otp:lock:{ph}")
        if lock_ttl and lock_ttl > 0:
            raise Limited(lock_ttl, "phone_locked")
        wait = int(client.eval(_COOLDOWN, 1, f"otp:cool:{ph}", settings.OTP_RESEND_AFTER_SECONDS))
        if wait > 0:
            raise Limited(wait, "resend_cooldown")
        n, ttl = client.eval(_INCR_WITH_TTL, 1, f"otp:day:{ph}", 86400)
        if int(n) > settings.OTP_RATE_PHONE_PER_DAY:
            raise Limited(max(int(ttl), 1), "phone_daily_cap")
        if ip:
            n, ttl = client.eval(_INCR_WITH_TTL, 1, f"otp:ip:{_h(ip)}", 3600)
            if int(n) > settings.OTP_RATE_IP_PER_HOUR:
                raise Limited(max(int(ttl), 1), "ip_hourly_cap")
    except redis.RedisError as exc:
        raise RateLimitBackendDown(type(exc).__name__) from exc
    finally:
        client.close()


def lock_phone(phone_e164: str) -> int:
    """Escalating temporary lock after an exhausted challenge (base * 2^(n-1), capped)."""
    ph = _h(phone_e164)
    client = _client()
    try:
        return int(
            client.eval(
                _LOCK_ESCALATE,
                2,
                f"otp:lock:{ph}",
                f"otp:lockn:{ph}",
                settings.OTP_LOCK_BASE_SECONDS,
                settings.OTP_LOCK_MAX_SECONDS,
                86400,
            )
        )
    except redis.RedisError as exc:
        raise RateLimitBackendDown(type(exc).__name__) from exc
    finally:
        client.close()
