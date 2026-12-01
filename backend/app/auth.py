import hmac


def valid_ingest_key(provided: str | None, configured: str | None) -> bool:
    return bool(provided and configured and hmac.compare_digest(provided, configured))
