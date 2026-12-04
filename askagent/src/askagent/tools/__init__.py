"""Track 1 tools. TOOLS maps the name the Tool Agent uses to the function it calls."""
from . import cgpa, dates

TOOLS = {
    "cgpa": cgpa.run,
    "academic_date": dates.run,
}

TOOL_DESCRIPTIONS = """Available tools (call one or more):

1. cgpa: grade calculations using FAST grade points.
   args, one of these shapes:
   - {"courses": [{"credit_hours": 3, "grade": "B+"}, ...]}                         -> SGPA of these courses
   - {"prev_cgpa": 2.7, "prev_credits": 90, "courses": [...]}                         -> new CGPA after this semester
   - {"prev_cgpa": 2.7, "prev_credits": 90, "target_cgpa": 3.0, "next_credits": 15}  -> GPA needed to reach a target
   For an updated CGPA, add "previous_grade" to a repeated course when the student's
   prior CGPA already includes that grade at the same credit weight.

2. academic_date: deadlines in the 2026 academic calendars (Spring, Summer, Fall 2026).
   args: {"action": "add_drop" | "freeze" | "withdraw", "on_date": "YYYY-MM-DD" or null for today,
          "semester": null or "spring_2026" | "summer_2026" | "fall_2026"}
"""
