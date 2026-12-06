import pytest

from askagent.tools import cgpa, dates


def test_grade_points_match_rule_2_3():
    assert cgpa.grade_points("A+") == 4.00
    assert cgpa.grade_points("B-") == 2.67
    assert cgpa.grade_points("D") == 1.00
    assert cgpa.grade_points("W") is None


def test_sgpa():
    r = cgpa.sgpa([{"credit_hours": 3, "grade": "A"}, {"credit_hours": 3, "grade": "B+"},
                   {"credit_hours": 4, "grade": "C"}])
    assert r["sgpa"] == 3.0 and r["credits"] == 10


def test_withdrawn_course_is_not_counted():
    r = cgpa.sgpa([{"credit_hours": 3, "grade": "A"}, {"credit_hours": 3, "grade": "W"}])
    assert r["sgpa"] == 4.0 and r["excluded_grades"] == ["W"]


def test_updated_cgpa_and_required_gpa():
    r = cgpa.updated_cgpa(2.5, 60, [{"credit_hours": 15, "grade": "A"}])
    assert r["cgpa"] == 2.8 and r["total_credits"] == 75
    need = cgpa.required_gpa(2.7, 90, 3.0, 15)
    assert need["required_gpa"] == 4.8 and not need["achievable"]


def test_repeated_course_replaces_old_grade_rule_2_7():
    # 30 credits at 2.0 included a 3-credit D; repeating it for an A removes the D's 3 points and 3 credits
    r = cgpa.updated_cgpa(2.0, 30, [{"credit_hours": 3, "grade": "A", "previous_grade": "D"}])
    assert r["total_credits"] == 30 and r["cgpa"] == round((60 - 3 + 12) / 30, 2)
    assert r["repeated_courses_replaced"] == ["D->A"]


def test_testset_tool_answers_match_the_tools():
    """Every expected_tool_result in the test set is what the tool really returns for tool_args."""
    import csv
    import json

    from askagent.config import ROOT
    from askagent.tools import TOOLS, primary_value
    rows = list(csv.DictReader(open(ROOT / "data" / "testset" / "testset.csv", encoding="utf-8")))
    assert len(rows) == 30
    assert sum(1 for r in rows if r["tool_name"]) >= 8
    assert sum(1 for r in rows if r["type"] == "unanswerable") >= 4
    for r in (r for r in rows if r["tool_name"]):
        result = TOOLS[r["tool_name"]](json.loads(r["tool_args"]))
        assert str(primary_value(r["tool_name"], result)) == r["expected_tool_result"] or \
            abs(float(primary_value(r["tool_name"], result)) - float(r["expected_tool_result"])) < 0.01, (r["q_id"], result)


def test_unknown_grade_raises():
    with pytest.raises(ValueError):
        cgpa.grade_points("E")


def test_fall_withdrawal_deadline():
    r = dates.check_deadline("withdraw", "2026-12-09")
    assert r["semester"] == "fall_2026" and r["deadline"] == "2026-12-11"
    assert r["allowed"] and r["days_left"] == 2
    assert not dates.check_deadline("withdraw", "2026-12-12")["allowed"]


def test_spring_withdrawal_is_derived_from_rule_4_25():
    r = dates.check_deadline("withdraw", "15 March")
    assert r["semester"] == "spring_2026" and r["deadline"] == "2026-05-15"
    assert "4.25" in r["derived_from_rule"]


def test_summer_has_no_freeze_deadline():
    r = dates.check_deadline("freeze", "2026-07-01")
    assert r["answerable"] is False


def test_date_parsing():
    assert dates.parse_date("9 Dec 2026").isoformat() == "2026-12-09"
    assert dates.parse_date("March 15").isoformat() == "2026-03-15"
