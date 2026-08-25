def processed_event_key(event_id: str) -> str:
    return f"citypulse:dedup:{event_id}"


def service_heartbeat_key(service_id: str) -> str:
    return f"citypulse:service:{service_id}:heartbeat"


def metrics_key(metric: str) -> str:
    return f"citypulse:metrics:{metric}"


def correlation_lock_key(fingerprint: str) -> str:
    return f"citypulse:correlation:lock:{fingerprint}"


def rate_limit_key(scope: str, identity: str, window: int) -> str:
    return f"citypulse:ratelimit:{scope}:{identity}:{window}"
