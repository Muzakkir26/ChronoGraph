from extraction.prompts import FEW_SHOT_EXAMPLES, SYSTEM_PROMPT, build_extraction_prompt
from graph.models import ALLOWED_ACTIONS, ALLOWED_LABELS, ALLOWED_RELATIONS, ExtractionRecord


def test_system_prompt_enforces_schema_constants():
    for label in ALLOWED_LABELS:
        assert label in SYSTEM_PROMPT
    for rel in ALLOWED_RELATIONS:
        assert rel in SYSTEM_PROMPT
    for action in ALLOWED_ACTIONS:
        assert action in SYSTEM_PROMPT


def test_few_shot_examples_match_member04_extraction_contract():
    assert len(FEW_SHOT_EXAMPLES) >= 2
    for example in FEW_SHOT_EXAMPLES:
        validated = ExtractionRecord.model_validate(example)
        assert len(validated.triples) >= 2


def test_build_extraction_prompt_embeds_message_fields():
    sample = {
        "id": "jira-ops-104-2023-01-20",
        "source": "jira",
        "channel_or_repo": "OPS-104",
        "author": "ananya",
        "timestamp": "2023-01-20T10:15:00Z",
        "text": "Investigate AWS RDS cost spike.",
    }
    prompt = build_extraction_prompt(sample)
    assert "system" in prompt and "user" in prompt
    assert "jira-ops-104-2023-01-20" in prompt["user"]
    assert "2023-01-20T10:15:00Z" in prompt["user"]
    assert "Investigate AWS RDS cost spike." in prompt["user"]
