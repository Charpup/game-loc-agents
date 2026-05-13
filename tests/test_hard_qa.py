from game_loc_agents.quality.hard_qa import run_hard_qa
from game_loc_agents.schemas import NormalizedRow, TranslationRow


def test_hard_qa_blocks_row_count_and_placeholder_mismatch():
    normalized = [
        NormalizedRow(row_id="r1", source="A {count}", normalized_source="A __GLA_TOKEN_0000__", signature=["{count}"]),
        NormalizedRow(row_id="r2", source="B", normalized_source="B", signature=[]),
    ]
    translated = [
        TranslationRow(row_id="r1", normalized_source="A __GLA_TOKEN_0000__", translation="一个", signature=["{count}"]),
    ]

    report = run_hard_qa(normalized, translated)

    assert report.status == "FAIL"
    assert {issue.code for issue in report.issues} >= {"ROW_COUNT_MISMATCH", "ROW_ID_MISMATCH", "PLACEHOLDER_TOKEN_MISMATCH"}


def test_hard_qa_passes_preserved_rows_and_tokens():
    normalized = [NormalizedRow(row_id="r1", source="A {count}", normalized_source="A __GLA_TOKEN_0000__", signature=["{count}"])]
    translated = [TranslationRow(row_id="r1", normalized_source="A __GLA_TOKEN_0000__", translation="一个 __GLA_TOKEN_0000__", signature=["{count}"])]

    assert run_hard_qa(normalized, translated).status == "PASS"
