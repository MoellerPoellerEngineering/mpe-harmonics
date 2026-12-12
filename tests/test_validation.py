
import pandas as pd
import pytest

from validation import validate_limits, validate_mapping, validate_result


@pytest.mark.parametrize("column", ["Harmonic Order", "A"])
def test_infinite_values_are_not_valid_results_or_limits(column):
    frame = pd.DataFrame({"Harmonic Order": [2, 3], "A": [3, 4]})
    frame[column] = ["inf", 3]
    assert validate_result(frame).errors
    assert validate_limits(frame).errors



def test_result_validation_reports_unmapped_and_duplicate_inputs():
    results = pd.DataFrame(
        [
            [2, 1.0, 1.0, 1.0],
            [3, 2.0, 2.0, "bad"],
            [3, 3.0, 3.0, 3.0],
        ],
        columns=["Harmonic Order", "A.0", "A.0", "A99"],
    )
    report = validate_result(results, {"A.0"}, "Synthetic location")
    messages = " ".join(report.errors)
    assert "duplicate case column" in messages
    assert "duplicate harmonic order" in messages
    assert any("missing from the mapping" in message for message in report.warnings)
    assert "non-numeric result value" in messages


def test_unmapped_case_is_a_nonblocking_warning():
    results = pd.DataFrame(
        [[2, 1.0, 0.5], [3, 0.2, 0.1]],
        columns=["Harmonic Order", "A.0", "A130.1"],
    )

    report = validate_result(results, {"A.0"}, "Synthetic location")

    assert report.is_valid
    assert not report.errors
    assert len(report.warnings) == 1
    assert "Unmapped and All" in report.warnings[0]
    assert "A130.1" in report.warnings[0]


def test_limit_validation_allows_blank_values_but_rejects_duplicate_orders():
    limits = pd.DataFrame(
        {
            "Harmonic Order": [2, 3, 3],
            "Planning level": [1.0, None, 2.0],
        }
    )
    report = validate_limits(limits, "Synthetic limits")
    assert any("duplicate harmonic order" in message for message in report.errors)
    assert not any("non-numeric" in message for message in report.errors)
