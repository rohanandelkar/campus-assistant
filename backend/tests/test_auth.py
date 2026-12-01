from app.auth import valid_ingest_key


def test_ingestion_requires_configured_matching_key():
    assert valid_ingest_key("secret", "secret")
    assert not valid_ingest_key("wrong", "secret")
    assert not valid_ingest_key("secret", None)
    assert not valid_ingest_key(None, "secret")
