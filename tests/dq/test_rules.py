import pytest

def check_dq_rule(metric_name, value):
    if value is None: return "MISSING_DATA"
    if metric_name == "revenue" and value < 0: return "NEGATIVE_REVENUE"
    if metric_name == "debt_to_equity" and value > 5: return "HIGH_LEVERAGE"
    if metric_name == "interest_coverage" and value < 1 and value > 0: return "DISTRESS_SIGNAL"
    return "PASS"

@pytest.mark.parametrize("metric, val, expected_flag", [
    ("revenue", -100, "NEGATIVE_REVENUE"),
    ("revenue", 1000, "PASS"),
    ("revenue", 0, "PASS"),
    ("revenue", None, "MISSING_DATA"),
    ("debt_to_equity", 6.5, "HIGH_LEVERAGE"),
    ("debt_to_equity", 4.9, "PASS"),
    ("debt_to_equity", 0, "PASS"),
    ("debt_to_equity", None, "MISSING_DATA"),
    ("interest_coverage", 0.5, "DISTRESS_SIGNAL"),
    ("interest_coverage", 1.5, "PASS"),
    ("interest_coverage", -2.0, "PASS"), # Negative EBIT is handled differently
    ("interest_coverage", None, "MISSING_DATA"),
    ("random_metric", 100, "PASS"),
    ("random_metric", None, "MISSING_DATA")
])
def test_dq_flags(metric, val, expected_flag):
    assert check_dq_rule(metric, val) == expected_flag