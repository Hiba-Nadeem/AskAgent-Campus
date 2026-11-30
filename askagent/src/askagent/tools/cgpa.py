"""CGPA calculator (Track 1 tool #1).

Grade points come from data/tools/grade_points.json, which copies Rule 2.3 of the
2026 Academic Rules, so the tool and the corpus cannot disagree.

    sgpa(courses)                                   -> SGPA of one semester
    updated_cgpa(prev_cgpa, prev_credits, courses)  -> CGPA after this semester
    required_gpa(prev_cgpa, prev_credits, target, next_credits) -> GPA needed next semester

`courses` is a list of {"credit_hours": int, "grade": "B+"}.
Not modelled yet (TODO if your test set needs it): Rule 2.7, where a repeated course
replaces the earlier grade in the CGPA.
"""
import json
from functools import lru_cache

from ..config import settings


@lru_cache(maxsize=1)
def _table():
    return json.loads((settings.tools_dir / "grade_points.json").read_text(encoding="utf-8"))


def grade_points(grade: str) -> float | None:
    """Points for a letter grade, or None for grades that do not count in the GPA (W, I, S, U)."""
    g = grade.strip().upper()
    t = _table()
    if g in t["points"]:
        return t["points"][g]
    if g in t["fail_attendance"]:
        return t["fail_attendance"][g]
    if g in t["not_in_gpa"]:
        return None
    raise ValueError(f"Unknown grade {grade!r}. Valid grades: {', '.join(t['points'])}, FA, W, I")


def sgpa(courses: list[dict]) -> dict:
    """SGPA = sum(points x credits) / sum(credits) over graded courses (Rules 2.4-2.5)."""
    quality, credits, skipped = 0.0, 0, []
    for c in courses:
        p = grade_points(c["grade"])
        if p is None:
            skipped.append(c["grade"])
            continue
        quality += p * c["credit_hours"]
        credits += c["credit_hours"]
    if credits == 0:
        raise ValueError("No graded courses to average.")
    return {"sgpa": round(quality / credits, 2), "credits": credits, "quality_points": round(quality, 2),
            "excluded_grades": skipped}


def updated_cgpa(prev_cgpa: float, prev_credits: int, courses: list[dict]) -> dict:
    """CGPA is the credit-weighted average over all semesters (Rule 2.6)."""
    sem = sgpa(courses)
    total_credits = prev_credits + sem["credits"]
    cgpa = (prev_cgpa * prev_credits + sem["quality_points"]) / total_credits
    return {"sgpa": sem["sgpa"], "cgpa": round(cgpa, 2), "total_credits": total_credits,
            "below_warning_threshold": cgpa < _table()["warning_threshold_cgpa"]}


def required_gpa(prev_cgpa: float, prev_credits: int, target_cgpa: float, next_credits: int) -> dict:
    """GPA needed over `next_credits` to reach `target_cgpa`."""
    needed = (target_cgpa * (prev_credits + next_credits) - prev_cgpa * prev_credits) / next_credits
    return {"required_gpa": round(needed, 2), "achievable": needed <= 4.0,
            "note": "Above 4.00 means the target cannot be reached in one semester." if needed > 4.0 else ""}


def run(args: dict) -> dict:
    """Entry point used by the Tool Agent. Picks the function from the arguments given."""
    if "target_cgpa" in args:
        return required_gpa(float(args["prev_cgpa"]), int(args["prev_credits"]),
                            float(args["target_cgpa"]), int(args["next_credits"]))
    if args.get("prev_cgpa") is not None and args.get("prev_credits"):
        return updated_cgpa(float(args["prev_cgpa"]), int(args["prev_credits"]), args["courses"])
    return sgpa(args["courses"])
