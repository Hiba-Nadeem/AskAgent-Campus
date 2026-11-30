"""The three 2026 academic calendars.

- Fall 2026 Academic Plan: image of the signed plan (not posted publicly), transcribed by hand.
- Summer 2026 Academic Plan: one-page scanned PDF, transcribed by hand.
- Spring 2026 quiz/exam schedule (Lahore campus): Excel file, parsed directly.

Every date with a printed weekday was checked against the real calendar. Three
weekday labels in the originals are wrong; they are kept as published and listed
in the README.
"""
import os
import xlrd

FALL_2026 = """National University of Computer & Emerging Sciences. Fall 2026 Academic Plan. Issued by the Controller of Examinations, August 10, 2026.

No. | Week | Description | Date
1 | -1 | Communicating Classes Schedule to all concerned | 10 Aug 2026 (Mon)
2 | -1 | Orientation of New Batches of Fall 2026 | 10-13 Aug 2026 (Mon to Thu)
3 | -1 | Readmission Test, Academic Warning III Students of SU26 | 13 Aug 2026 (Thu)
4 | -1 | Online Registration of Courses | 12-17 Aug 2026 (Wed to Mon)
5 | 1 | First Day of Classes | 17 Aug 2026 (Mon)
6 | 2 | Deadline for Add and Drop of Courses/Labs | 28 Aug 2026 (Fri)
7 | 4 | Deadline for Semester Freeze | 07 Sep 2026 (Mon)
8 | 5 | First Feedback of Faculty/Courses | 14 Sep 2026 (Mon)
9 | 5-6 | First Sessional Examination | 19-23 Sep 2026 (Sat to Wed)
10 | 7 | Announcement of Results of 1st Sessional Examinations | 30 Sep 2026 (Wed)
11 | 11-12 | Second Sessional Examination | 29 Oct - 02 Nov 2026 (Thu to Mon)
12 | 13 | Announcement of Results of 2nd Sessional Examinations | 13 Nov 2026 (Fri)
13 | 15-16 | FYP Evaluation/Defense of Thesis | 23 Nov - 04 Dec 2026 (Mon to Fri)
14 | 16 | Second Feedback of Faculty/Courses | 01 Dec 2026 (Mon)
15 | 16 | Last Day of Classes | 04 Dec 2026 (Fri)
16 | 17 | Makeup Week | 07-11 Dec 2026 (Mon to Fri)
17 | 17 | Deadline for the Withdrawal from Courses | 11 Dec 2026 (Fri)
18 | 18-21 | Final Examinations | 14 Dec 2026 - 08 Jan 2027 (Mon-Fri)
19 | 19-21 | Show-up of Final Examination Papers | 21 Dec 2026 - 08 Jan 2027 (Mon-Fri)
20 | 22 | Announcement of Results of Final Examinations | 11 Jan 2027 (Mon)

### Holidays in Fall 2026 semester

- 14th Aug: Independence Day
- 26th Aug: Eid Milad Nabi (subject to lunar calendar)
- 9th Nov: Iqbal Day
- 25th Dec: Quaid's Birthday"""

SUMMER_2026 = """National University of Computer & Emerging Sciences. Summer 2026 Academic Plan. Issued by the Controller of Examinations, May 13, 2026.

No | Week | Description | Date
1 | -1 | Announcement of Courses/Class Schedule | 10-June-2026 (Wed)
2 | -1 | Online Registration of Courses | 11-13 June-2026 (Thu-Sat)
3 | 1 | First day of Classes | 15-June-2026 (Mon)
4 | 1 | Deadline for Add and Drop of Courses/Labs | 20-Jun-2026 (Sat)
5 | 5 | Midterm Examination | 13-14 Jul 2026 (Mon-Tue)
6 | 6 | Announcement of Results of Midterm Exam | 22 Jul-2026 (Wed)
7 | 7-8 | Feedback for Faculty/Courses | July 31 - Aug 8, 2026
8 | 8 | Last Day of Classes | 7-Aug-2026 (Fri)
9 | 8 | Deadline for withdrawal from courses | 7-Aug-2026 (Fri)
10 | 9 | Final Examinations | 10-12, Aug-2026 (Mon-Wed)
11 | 10 | Show-up of Final Examination papers | 17-Aug-2026 (Mon)
12 | 10 | Announcement of results of final examinations | 17-Aug-2026 (Mon)

### Rules for Summer Semester

1. Summer semester will be offered as an optional semester of 8 weeks duration.

2. The contact hours per week during the Summer Semester will be doubled to ensure that the course is completely taught in summer (with half the duration as compared to a regular semester).

3. Students can register in the summer semester for courses which they have previously taken and were awarded a letter grade. Students having W grades in the course(s) cannot register in the summer semester with that course(s).

4. A student cannot register for a new course in the summer semester.

5. A student will be allowed to repeat a maximum of 2 courses (with associated labs if any).

6. Warning Count is incremented/decremented in summer semester.

7. A student can withdraw from a summer course on or before the last day of classes.

8. For a course to be offered a minimum of ten (10) students should register for a summer course.

9. Research courses or projects will not be offered.

10. Financial assistance, scholarship or fee concession is not available in summer semester.

11. There shall be a single sessional exam of two-hour duration.

12. Minimum of 5 assignments/quizzes shall be given to the students for each summer course.

13. A permanent faculty should be assigned to teach the summer course (s). Visiting faculty shall not be employed during summer semester, except where the course was offered in a regular semester by the same visiting member.

14. A permanent faculty member can only teach a single summer course or max. two sections of the same course.

15. The grading of the summer course shall be tied to the same course offered in the last regular semester. In case the average marks of the summer course are higher than the regular course, the average marks of the summer course shall be scaled down to the same level as the regular course and then graded."""


def spring_2026(path):
    """Parse the Lahore Spring 2026 quiz and exam schedule from the Excel file."""
    sh = xlrd.open_workbook(path).sheet_by_name("Spring 2026")
    cells = [[str(sh.cell_value(r, c)).strip() for c in range(sh.ncols)] for r in range(sh.nrows)]
    out = ["National University of Computer and Emerging Sciences, Lahore. Spring 2026 semester: schedule for quizzes and exams. Weeks run Monday to Friday unless days are given.",
           "", "Week | From | To | Quizzes / Activity | Sessional Exams"]
    holidays, in_holidays, results = [], False, ""
    for row in cells:
        a = row[0]
        if a.startswith("Announcement of Results"):
            results = a
            continue
        if a == "Holidays":
            in_holidays = True
            continue
        if in_holidays:
            if a == "*":
                holidays.append(f"* {row[1]}")
            elif a:
                holidays.append(f"- {a}: {' '.join(row[1].split())}")
            continue
        if row[1] and row[2] and a not in ("Week No.", ""):
            week = a[:-2] if a.endswith(".0") else a
            out.append(" | ".join([week, row[1], row[2], row[3], row[4]]).rstrip(" |"))
    out += ["", results.replace("Announcement of Results", "Announcement of Results:"), "", "### Holidays", ""] + holidays
    return "\n".join(out)


def build(raw_dir):
    return [
        ("cal_fall_2026_academic_plan", "FAST Fall 2026 Academic Plan (Semester Calendar)", FALL_2026, {
            "source_title": "Fall 2026 Academic Plan, Controller of Examinations",
            "source_url": "file:corpus_build/raw/FAST_Fall_2026_Academic_Plan.jpg (circulated to students; not posted on nu.edu.pk)",
            "document_date": "2026-08-10", "doc_type": "academic_calendar",
            "extraction": "Transcribed by hand from image; weekdays checked"}),
        ("cal_spring_2026_quiz_exam_schedule_lahore", "FAST Lahore Spring 2026 Schedule for Quizzes and Exams",
         spring_2026(os.path.join(raw_dir, "FAST_Schedule_for_ExamTests_Spring_2026.xls")), {
            "source_title": "Schedule for Quizzes & Exams, Spring 2026 (Lahore campus)",
            "source_url": "file:corpus_build/raw/FAST_Schedule_for_ExamTests_Spring_2026.xls (circulated to students; not posted on nu.edu.pk)",
            "document_date": "2025-12-30", "doc_type": "academic_calendar",
            "extraction": "Parsed from Excel file; weekdays checked"}),
        ("cal_summer_2026_academic_plan", "FAST Summer 2026 Academic Plan and Rules for Summer Semester", SUMMER_2026, {
            "source_title": "Summer 2026 Academic Plan, Controller of Examinations",
            "source_url": "file:corpus_build/raw/FAST_Summer_2026_Study_Plan.pdf (circulated to students; not posted on nu.edu.pk)",
            "document_date": "2026-05-13", "doc_type": "academic_calendar",
            "extraction": "Transcribed by hand from scanned PDF; weekdays checked"}),
    ]
