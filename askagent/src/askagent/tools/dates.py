"""Academic date calculator (Track 1 tool #2).

Answers questions like "Can I still withdraw on 15 March?" from the 2026 calendars in
data/tools/academic_calendar_2026.json.

    check_deadline("withdraw", "2026-12-09") -> allowed, deadline, days left, source
    semester_for("2026-12-09")              -> which 2026 semester a date falls in

Actions: add_drop, freeze, withdraw. Dates without a year are read as 2026.
"""
import json
import re
from datetime import date, datetime, timedelta
from functools import lru_cache

from ..config import settings

ACTION_NAMES = {"add_drop": "add or drop a course", "freeze": "freeze the semester", "withdraw": "withdraw from a course"}


@lru_cache(maxsize=1)
def _calendar():
    return json.loads((settings.tools_dir / "academic_calendar_2026.json").read_text(encoding="utf-8"))["semesters"]


def parse_date(text: str | None, default_year: int = 2026) -> date:
    """Accepts 2026-12-09, 9 Dec 2026, 15 March, Dec 9. None means today."""
    if text is None:
        return date.today()
    text = text.strip()
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text.replace(",", ""), fmt).date()
        except ValueError:
            pass
    no_year = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", text)
    for fmt in ("%d %B %Y", "%d %b %Y", "%B %d %Y", "%b %d %Y"):  # add the default year before parsing
        try:
            return datetime.strptime(f"{no_year} {default_year}", fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Could not read the date {text!r}. Use a format like 2026-12-09 or 9 Dec 2026.")


def _d(s: str) -> date:
    return date.fromisoformat(s)


def semester_for(day: date) -> str | None:
    """The semester whose window (one week before classes start .. results day) contains `day`."""
    for name, s in _calendar().items():
        if _d(s["classes_start"]) - timedelta(days=7) <= day <= _d(s["results"]):
            return name
    return None


def check_deadline(action: str, on_date: str | None = None, semester: str | None = None) -> dict:
    if action not in ACTION_NAMES:
        raise ValueError(f"Unknown action {action!r}. Use one of: {', '.join(ACTION_NAMES)}")
    day = parse_date(on_date)
    sem_name = semester or semester_for(day)
    if sem_name is None:
        return {"answerable": False, "date": day.isoformat(),
                "message": f"{day.isoformat()} is outside the 2026 semesters in the calendar."}
    sem = _calendar()[sem_name]
    rule = sem["deadlines"].get(action)
    if rule is None:
        return {"answerable": False, "semester": sem_name, "date": day.isoformat(),
                "message": f"The {sem_name.replace('_', ' ')} calendar has no deadline to {ACTION_NAMES[action]}."}
    deadline = _d(rule["date"])
    days_left = (deadline - day).days
    return {
        "answerable": True,
        "semester": sem_name,
        "action": action,
        "date": day.isoformat(),
        "deadline": deadline.isoformat(),
        "allowed": days_left >= 0,
        "days_left": days_left,
        "derived_from_rule": rule.get("rule") if rule.get("derived") else None,
        "source_doc": sem["source_doc"],
    }


def run(args: dict) -> dict:
    """Entry point used by the Tool Agent."""
    return check_deadline(args["action"], args.get("on_date"), args.get("semester"))
