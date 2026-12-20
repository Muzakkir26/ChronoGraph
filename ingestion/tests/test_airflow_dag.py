from pathlib import Path

from ingestion.dags.chronograph_ingestion_dag import (
    ingest_github_task,
    ingest_jira_task,
    ingest_slack_task,
    run_local_dag,
)


def test_individual_source_ingestion_tasks():
    assert ingest_slack_task() == 21
    assert ingest_github_task() == 15
    assert ingest_jira_task() == 15


def test_run_local_dag_executes_full_workflow(tmp_path: Path):
    out_file = tmp_path / "cleaned_messages.json"
    summary = run_local_dag(output_path=out_file)

    assert summary["slack_count"] == 21
    assert summary["github_count"] == 15
    assert summary["jira_count"] == 15
    assert summary["cleaned_count"] == 51
    assert summary["extraction_status"]["ready_for_extraction"] is True
    assert summary["extraction_status"]["total_messages"] == 51
    assert summary["extraction_status"]["sources"] == ["github", "jira", "slack"]
