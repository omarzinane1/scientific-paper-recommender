import json
from pathlib import Path

import pyarrow.parquet as pq
import pytest

from research_model.metadata.arxiv_reader import new_digest, read_batches
from research_model.metadata.pipeline import load_config, process_jsonl

CONFIG = Path(__file__).resolve().parents[2] / "configs/data/arxiv_metadata.yaml"


def test_streaming_parquet_quality_and_determinism(tmp_path):
    source = tmp_path / "input" / "snapshot.jsonl"
    source.parent.mkdir()
    row = {
        "id": " 2301.00001 ",
        "title": " Test\n title ",
        "abstract": "Résumé",
        "categories": "cs.AI cs.LG",
        "authors": "A",
        "submitter": "excluded",
    }
    second = {"id": "hep-th/9901001v1", "title": "", "abstract": None, "categories": ""}
    source.write_text(
        "\n".join(
            [
                json.dumps(row),
                "{invalid",
                json.dumps(second),
                json.dumps(row),
                "[]",
                json.dumps({"id": ""}),
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    counters = {"total_lines": 0, "malformed_json": 0, "invalid_records": 0}
    batches = list(read_batches(source, 1, counters, new_digest()))
    assert max(map(len, batches)) == 1
    config = load_config(CONFIG)
    config["batch_size"] = 1
    result = process_jsonl(source, tmp_path / "out1", config)
    other = process_jsonl(source, tmp_path / "out2", config)
    stats = result["summary"]
    assert (stats["total_lines"], stats["malformed_json"], stats["invalid_records"]) == (6, 1, 2)
    assert (stats["records_written"], stats["identical_duplicates"], stats["duplicate_ids"]) == (
        2,
        1,
        1,
    )
    assert stats["empty"]["title"] == 1 and stats["missing"]["abstract"] == 1
    assert stats["missing"]["doi"] == 2 and stats["distinct_category_codes"] == 2
    table = pq.read_table(result["parquet"])
    assert table.num_rows == 2 and "submitter" not in table.column_names
    assert table.to_pylist()[0]["title_clean"] == "Test title"
    assert result["manifest"]["output_sha256"] == other["manifest"]["output_sha256"]
    with pytest.raises(FileExistsError):
        process_jsonl(source, tmp_path / "out1", config)


def test_conflicting_duplicate_never_published(tmp_path):
    source = tmp_path / "input" / "snapshot.jsonl"
    source.parent.mkdir()
    source.write_text(
        "\n".join(
            [json.dumps({"id": "id", "title": "one"}), json.dumps({"id": "id", "title": "two"})]
        ),
        encoding="utf-8",
    )
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="Conflicting normalized IDs"):
        process_jsonl(source, out, load_config(CONFIG))
    assert not list(out.glob("*.parquet"))
