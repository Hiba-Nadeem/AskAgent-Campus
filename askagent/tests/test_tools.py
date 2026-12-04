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


def test_unknown_grade_raises():
    with pytest.raises(ValueError):
        cgpa.grade_points("E")


def test_updated_cgpa_replaces_even_a_higher_previous_grade():
    courses = [{"credit_hours": 3, "grade": "C", "previous_grade": "A"},
               {"credit_hours": 3, "grade": "B"}]
    result = cgpa.run({"prev_cgpa": 3.0, "prev_credits": 30, "courses": courses})
    assert result["sgpa"] == 2.5
    assert result["cgpa"] == 2.82
    assert result["total_credits"] == 33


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
