"""Track 1 tools. TOOLS maps the name the Tool Agent uses to the function it calls."""
from . import cgpa, dates

TOOLS = {
    "cgpa": cgpa.run,
    "academic_date": dates.run,
}

def primary_value(tool: str, result: dict):
    """The one value a tool call is judged on in Part D (tool accuracy)."""
    if tool == "academic_date":
        return result.get("allowed")
    for key in ("required_gpa", "cgpa", "sgpa"):  # most specific calculation first
        if key in result:
            return result[key]
    return None


TOOL_DESCRIPTIONS ="""Available tools (call one or more):

1. cgpa: grade calculations using FAST grade points.
   args, one of these shapes:
   - {"courses": [{"credit_hours": 3, "grade": "B+"}, ...]}                         -> SGPA of these courses
   - {"prev_cgpa": 2.7, "prev_credits": 90, "courses": [...]}                         -> new CGPA after this semester
     (for a repeated course add "previous_grade": "D" to it; only the new grade then counts, Rule 2.7)
   - {"prev_cgpa": 2.7, "prev_credits": 90, "target_cgpa": 3.0, "next_credits": 15}  -> GPA needed to reach a target

2. academic_date: deadlines in the 2026 academic calendars (Spring, Summer, Fall 2026).
   args: {"action": "add_drop" | "freeze" | "withdraw", "on_date": "YYYY-MM-DD" or null for today,
          "semester": null or "spring_2026" | "summer_2026" | "fall_2026"}
"""
