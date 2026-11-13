import json

import pytest

from custom_selections import (
    LIBRARY_SCHEMA_VERSION,
    MAX_LIBRARY_BYTES,
    matching_case_codes,
    new_rule,
    normalised_tokens,
    parse_library,
    phrase_matches,
    rule_expression,
    rule_matches_description,
    serialise_library,
    suggested_rule_name,
    validate_library,
)


def _rule(*, all=(), any=(), exclude=()):
    return {"all": list(all), "any": list(any), "exclude": list(exclude)}


def test_all_block_requires_every_phrase_and_any_block_groups_alternatives():
    strict = _rule(all=["3 circuits", "no filter banks"])
    assert rule_matches_description(
        "3 circuits (A, B, and C), no filter banks", strict
    )
    assert not rule_matches_description("3 circuits and no WTGs", strict)
    assert not rule_matches_description("2 circuits, no filter banks", strict)

    alternatives = _rule(
        all=["3 circuits"],
        any=["no filter banks", "no WTGs"],
    )
    assert rule_matches_description("3 circuits; with filter banks and no WTGs", alternatives)
    assert rule_matches_description("3 circuits; no filter banks and with WTGs", alternatives)
    assert not rule_matches_description("3 circuits; with filters and with WTGs", alternatives)


def test_exclusion_is_negated_and_does_not_match_positive_filter_word_alone():
    rule = _rule(all=["3 circuits"], exclude=["Area_B"])
    assert rule_matches_description("3 circuits; Area_A", rule)
    assert not rule_matches_description("3 circuits; Area_B", rule)

    filter_rule = _rule(all=["no filter banks"])
    assert phrase_matches("no filter banks", "no filter banks")
    assert not rule_matches_description("with filter banks", filter_rule)


def test_units_plural_variants_case_whitespace_and_punctuation_are_normalised():
    assert normalised_tokens("  NO 154-kV   FILTERS ") == (
        "no",
        "154kv",
        "filter",
    )
    assert phrase_matches("No filter banks", "no filter banks")
    assert phrase_matches("3 CIRCUITS (A, B, AND C)", "3 circuits, (a b and c)")
    assert not phrase_matches("13 circuits and no filters", "3 circuits")


def test_comma_separated_phrase_remains_one_rule_term():
    phrase = "3 circuits (A, B, and C)"
    rule = new_rule("Comma phrase", [phrase], [], [])
    assert rule["all"] == [phrase]
    assert phrase_matches("3 circuits, A, B, and C", phrase)


def test_optional_blocks_and_negative_only_any_only_rules():
    assert rule_matches_description("contains WTGs", _rule(any=["WTGs"]))
    assert not rule_matches_description("without generators", _rule(any=["WTGs"]))
    assert rule_matches_description("contains WTGs", _rule(exclude=["Area_B"]))
    assert not rule_matches_description("Area_B with WTGs", _rule(exclude=["Area_B"]))
    assert rule_matches_description("anything", _rule())


def test_mapping_filter_preserves_distinct_codes_and_skips_missing_descriptions():
    rule = _rule(all=["3 circuits"])
    descriptions = {
        "A1": "3 circuits and no WTGs",
        "A2": "3 circuits and no WTGs",
        "A3": "13 circuits and no WTGs",
        "A4": "",
    }
    matches, missing = matching_case_codes(
        ["A1", "A2", "A3", "A4", "unmapped"], descriptions, rule
    )
    assert matches == ["A1", "A2"]
    assert missing == 2


def test_rule_validation_generates_blank_names_and_rejects_empty_rules_or_duplicates():
    with pytest.raises(ValueError, match="at least one phrase"):
        new_rule("Empty", [], [], [])

    generated = new_rule("   ", ["3 circuits", "no filter banks"], [], [])
    assert generated["name"] == "3 circuits + no filter banks"

    first = new_rule("Operating cases", ["WTGs"], [], [])
    with pytest.raises(ValueError, match="already exists"):
        new_rule(" operating CASES ", ["Area_A"], [], [], [first])
    with pytest.raises(ValueError, match="duplicate phrase"):
        new_rule("Duplicate terms", ["Circuit count", "circuit count"], [], [])


def test_generated_rule_names_follow_conditions_and_get_unique_suffixes():
    first = new_rule("", ["3 circuits"], ["no filters", "no WTGs"], [])
    second = new_rule("", ["3 circuits"], ["no filters", "no WTGs"], [], [first])
    excluded = new_rule("", ["3 circuits"], [], ["Area_B"])

    assert first["name"] == "3 circuits — no filters or no WTGs"
    assert second["name"] == "3 circuits — no filters or no WTGs (2)"
    assert excluded["name"] == "3 circuits — excluding Area_B"
    assert suggested_rule_name([], [], [], [first]) == "Custom selection"


def test_boolean_preview_makes_block_precedence_explicit():
    expression = rule_expression(
        _rule(
            all=["3 circuits", "no filter"],
            any=["no WTGs", "no filter bank"],
            exclude=["Area_B"],
        )
    )
    assert expression == (
        'contains("3 circuits") AND contains("no filter") AND '
        '(contains("no WTGs") OR contains("no filter bank")) AND '
        'NOT (contains("Area_B"))'
    )


def test_in_memory_library_rejects_duplicate_ids_and_names():
    first = new_rule("First", ["WTGs"], [], [])
    duplicate_id = [{**first}, {**first, "name": "Second"}]
    with pytest.raises(ValueError, match="ID already exists"):
        validate_library(duplicate_id)

    second = new_rule("Second", ["Area_B"], [], [], [first])
    with pytest.raises(ValueError, match="already exists"):
        validate_library([first, {**second, "name": " first "}])


def test_json_library_round_trip_preserves_rule_order_ids_and_unicode():
    first = new_rule("3 circuits — filter", ["3 circuits"], ["no filtre"], [])
    second = new_rule("Excluding Area_B", [], ["no WTGs"], ["Area_B"], [first])

    exported = serialise_library([first, second])
    document = json.loads(exported)

    assert document["schema_version"] == LIBRARY_SCHEMA_VERSION
    assert parse_library(exported.encode("utf-8")) == [first, second]


@pytest.mark.parametrize(
    "payload, message",
    [
        (b"{not-json", "not valid JSON"),
        (b"\xff", "UTF-8"),
        ('{"schema_version": 2, "selections": []}', "Unsupported"),
        ('{"schema_version": 1, "selections": {}, "extra": true}', "only"),
        ('{"schema_version": 1, "selections": [{}]}', "selection must contain"),
    ],
)
def test_json_library_rejects_malformed_or_unsupported_files(payload, message):
    with pytest.raises(ValueError, match=message):
        parse_library(payload)


def test_json_library_rejects_duplicate_rules_and_oversized_files():
    rule = new_rule("First", ["WTGs"], [], [])
    document = json.loads(serialise_library([rule]))
    document["selections"].append({**rule, "name": "Second"})
    with pytest.raises(ValueError, match="ID already exists"):
        parse_library(json.dumps(document))

    with pytest.raises(ValueError, match="1 MB"):
        parse_library(b" " * (MAX_LIBRARY_BYTES + 1))
