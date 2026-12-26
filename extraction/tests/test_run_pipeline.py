import json
from pathlib import Path

from extraction.run_pipeline import run_extraction_pipeline
from graph.models import ExtractionRecord


def test_run_extraction_pipeline_exports_neo4j_ready_json_array(tmp_path: Path):
    out_file = tmp_path / "extracted_triples.json"
    summary = run_extraction_pipeline(output_path=out_file, use_llm=False)

    assert summary["total_messages"] == 51
    assert summary["total_triples"] >= 100
    assert summary["rejected_triples"] == 0
    assert out_file.exists()

    raw_array = json.loads(out_file.read_text(encoding="utf-8"))
    assert isinstance(raw_array, list)
    assert len(raw_array) == 51

    # Verify every record loads identically to Member-04's graph/data_loader.py check
    for item in raw_array:
        record = ExtractionRecord.model_validate(item)
        assert len(record.triples) >= 1
