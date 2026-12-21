"""Airflow DAG for ChronoGraph nightly ingestion, cleaning, and triple preparation."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from ingestion.cleaner import DEFAULT_DATA_DIR, load_json_records, run_cleaning_pipeline

try:
    from airflow import DAG
    from airflow.operators.python import PythonOperator
except ImportError:  # Allows running and testing DAG task logic directly on Windows
    DAG = None
    PythonOperator = None


def ingest_slack_task(data_dir: Path = DEFAULT_DATA_DIR) -> int:
    """Pulls raw Slack history records from the mock feed."""
    records = load_json_records(data_dir / "mock_slack.json")
    print(f"[DAG: ingest_slack] Loaded {len(records)} Slack messages")
    return len(records)


def ingest_github_task(data_dir: Path = DEFAULT_DATA_DIR) -> int:
    """Pulls raw GitHub PR and commit history from the mock feed."""
    records = load_json_records(data_dir / "mock_github.json")
    print(f"[DAG: ingest_github] Loaded {len(records)} GitHub PRs")
    return len(records)


def ingest_jira_task(data_dir: Path = DEFAULT_DATA_DIR) -> int:
    """Pulls raw Jira architecture and security tickets from the mock feed."""
    records = load_json_records(data_dir / "mock_jira.json")
    print(f"[DAG: ingest_jira] Loaded {len(records)} Jira tickets")
    return len(records)


def clean_and_merge_task(
    data_dir: Path = DEFAULT_DATA_DIR,
    output_path: Path | None = None,
) -> int:
    """Cleans, deduplicates, validates, and sorts all three feeds by UTC timestamp."""
    cleaned = run_cleaning_pipeline(data_dir=data_dir, output_path=output_path)
    print(f"[DAG: clean_and_merge] Output contains {len(cleaned)} validated messages")
    return len(cleaned)


def prepare_extraction_task(
    cleaned_path: Path | None = None,
) -> dict[str, Any]:
    """Verifies cleaned records are ready for Llama 3 triple extraction."""
    target = cleaned_path or (DEFAULT_DATA_DIR / "cleaned_messages.json")
    records = load_json_records(target)
    summary = {
        "ready_for_extraction": len(records) > 0,
        "total_messages": len(records),
        "sources": sorted({r.get("source", "unknown") for r in records}),
    }
    print(f"[DAG: prepare_extraction] {summary}")
    return summary


def run_local_dag(
    data_dir: Path = DEFAULT_DATA_DIR,
    output_path: Path | None = None,
) -> dict[str, Any]:
    """Executes all DAG tasks locally in dependency order without requiring Airflow scheduler."""
    slack_count = ingest_slack_task(data_dir=data_dir)
    github_count = ingest_github_task(data_dir=data_dir)
    jira_count = ingest_jira_task(data_dir=data_dir)

    target_out = output_path or (data_dir / "cleaned_messages.json")
    cleaned_count = clean_and_merge_task(data_dir=data_dir, output_path=target_out)
    extraction_status = prepare_extraction_task(cleaned_path=target_out)

    return {
        "slack_count": slack_count,
        "github_count": github_count,
        "jira_count": jira_count,
        "cleaned_count": cleaned_count,
        "extraction_status": extraction_status,
    }


DEFAULT_ARGS = {
    "owner": "chronograph",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

dag = None
if DAG is not None and PythonOperator is not None:
    with DAG(
        dag_id="chronograph_ingestion_dag",
        default_args=DEFAULT_ARGS,
        description="Nightly ingestion and cleaning of Slack, GitHub, and Jira enterprise history",
        schedule="@daily",
        start_date=datetime(2026, 1, 1),
        catchup=False,
        tags=["chronograph", "ingestion", "graphrag"],
    ) as dag:
        t_slack = PythonOperator(task_id="ingest_slack", python_callable=ingest_slack_task)
        t_github = PythonOperator(task_id="ingest_github", python_callable=ingest_github_task)
        t_jira = PythonOperator(task_id="ingest_jira", python_callable=ingest_jira_task)
        t_clean = PythonOperator(task_id="clean_and_merge", python_callable=clean_and_merge_task)
        t_prep = PythonOperator(task_id="prepare_extraction", python_callable=prepare_extraction_task)

        [t_slack, t_github, t_jira] >> t_clean >> t_prep


if __name__ == "__main__":
    run_local_dag()
