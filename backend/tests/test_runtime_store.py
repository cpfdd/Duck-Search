from pathlib import Path

from app.schemas import ResearchJob, ResearchJobRequest
from app.services.runtime_store import load_runtime_model_list, write_runtime_model_list


TEST_OUTPUT_PATH = Path(__file__).with_name(".runtime_store_test_output.json")


def _clean_test_output() -> None:
    TEST_OUTPUT_PATH.unlink(missing_ok=True)
    TEST_OUTPUT_PATH.with_suffix(".tmp").unlink(missing_ok=True)


def test_runtime_store_loads_missing_file_as_empty_list() -> None:
    _clean_test_output()
    path = TEST_OUTPUT_PATH.with_name(".runtime_store_missing.json")
    path.unlink(missing_ok=True)

    assert load_runtime_model_list(path, ResearchJob) == []


def test_runtime_store_writes_and_loads_pydantic_models() -> None:
    _clean_test_output()
    job = ResearchJob(
        job_id="research_test_store",
        status="completed",
        request=ResearchJobRequest(query="Will Red Sea shipping risk rise?", provider="mock"),
        created_at="2026-05-26T00:00:00Z",
        updated_at="2026-05-26T00:01:00Z",
        completed_at="2026-05-26T00:01:00Z",
    )

    write_runtime_model_list(TEST_OUTPUT_PATH, [job])
    loaded_jobs = load_runtime_model_list(TEST_OUTPUT_PATH, ResearchJob)

    assert TEST_OUTPUT_PATH.exists()
    assert loaded_jobs == [job]
    _clean_test_output()
