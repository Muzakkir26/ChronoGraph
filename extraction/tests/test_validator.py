from extraction.triple_extractor import extract_triples_for_message
from extraction.validator import validate_extraction_record


BASE_MESSAGE = {
    "id": "slack-arch-2023-02-22-006",
    "source": "slack",
    "channel_or_repo": "#architecture",
    "author": "rohan",
    "timestamp": "2023-02-22T16:00:00Z",
    "text": "Team approved replacing Memcached with Redis for distributed session caching.",
}


def test_validator_keeps_grounded_triples_from_extractor():
    extracted = extract_triples_for_message(BASE_MESSAGE, use_llm=False)
    report = validate_extraction_record(extracted)

    assert report["rejected_count"] == 0
    assert report["kept_count"] == len(extracted["triples"])
    assert report["kept_count"] >= 4


def test_validator_rejects_hallucinated_person_tech_and_wrong_timestamp():
    noisy_record = {
        "message": BASE_MESSAGE,
        "triples": [
            # Valid grounded triple
            {
                "subject": {"label": "Person", "id": "rohan", "name": "Rohan"},
                "relation": "ADVOCATED_FOR",
                "object": {"label": "Technology", "id": "redis", "name": "Redis"},
                "timestamp": "2023-02-22T16:00:00Z",
                "source_id": "slack-arch-2023-02-22-006",
            },
            # Hallucinated technology ("Kubernetes" is not in text)
            {
                "subject": {"label": "Person", "id": "rohan", "name": "Rohan"},
                "relation": "ADVOCATED_FOR",
                "object": {"label": "Technology", "id": "kubernetes", "name": "Kubernetes"},
                "timestamp": "2023-02-22T16:00:00Z",
                "source_id": "slack-arch-2023-02-22-006",
            },
            # Hallucinated person ("Vikram" is not author or in text)
            {
                "subject": {"label": "Person", "id": "vikram", "name": "Vikram"},
                "relation": "ARGUED_AGAINST",
                "object": {"label": "Technology", "id": "memcached", "name": "Memcached"},
                "timestamp": "2023-02-22T16:00:00Z",
                "source_id": "slack-arch-2023-02-22-006",
            },
            # Wrong timestamp
            {
                "subject": {"label": "Person", "id": "rohan", "name": "Rohan"},
                "relation": "ARGUED_AGAINST",
                "object": {"label": "Technology", "id": "memcached", "name": "Memcached"},
                "timestamp": "2024-01-01T00:00:00Z",
                "source_id": "slack-arch-2023-02-22-006",
            },
        ],
    }

    report = validate_extraction_record(noisy_record)
    assert report["kept_count"] == 1
    assert report["rejected_count"] == 3
    reasons = " | ".join(r["reason"] for r in report["rejected"])
    assert "Kubernetes" in reasons
    assert "Vikram" in reasons
    assert "timestamp" in reasons
