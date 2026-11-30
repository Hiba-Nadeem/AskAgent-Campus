"""Hand-checked replacements for passages whose tables PDF extraction scrambles.

Each entry was transcribed from the rendered PDF page images and checked
line by line against them. Keyed by (source_id, chapter title).
"""

AR_RETAKE = """Retake examination application may be considered in the following cases:

Issue | Description | Documents Required
Marriage | Self or Sibling | Wedding Card and Marriage Certificate
Severe Illness | Hospitalization (Self/Immediate Family Member) | Hospitalization Certificate and Hospital Bill
Death | Immediate Family Member | Certificate
High Fever / Diarrhea Asthma | Self | Medical Certificate
Severe Injury | Injury leading to disruption in capability to appear for the exam | Supporting Documents and Medical Reports
ISSB Examination / Iqama Renewal | Actual dates must collide with the examination date. | Documentary Proof
Any religious festival/ event with fixed dates | Hajj | Travel documents or other related information

Retake examination applications will not be considered in the following cases:

1. Habitual Applicants. An applicant with more than 5 requests of retake in his or her academic career;

2. Applications with incomplete documents;

3. Students suffering from Coughs and Colds;

4. Religious events with flexible dates (such as Umrah, Aitekaf leave);

5. Students suffering from minor Injuries;

6. Marriage of cousins; and

7. Other cases not covered in the table above

### Notes

1. All applications along with supporting documents must be submitted within the specified timeframe on Flex;

2. A student travelling during exams due to a valid reason may be facilitated by conducting the same exam at the remote campus on the same day and time of the exam at the base campus. (Exam paper shall be sent through email to the concerned HoD at the remote campus);

3. Immediate Family Member includes Sibling, Parent, and Grand Parents;

4. If in doubt the student must contact the office before the academic exam. Extra time may be allowed to facilitate a student who has a medical condition; and

5. Above are just the guidelines. Final decision rests with the Campus Committee and the Campus Director."""

SH_LIBRARY_TABLE = """Library material is issued for the following duration:

Patron Group | Loan Limit | Max Renew | Loan Period | Fine Rate | Fine Ceiling
PhD | 07 | 02 | 01 Month(s) | PKR 10/item/day | PKR 5,000
Graduate | 05 | 02 | 01 Month(s) | PKR 10/item/day | PKR 5,000
Undergraduate | 04 | 02 | 02 Weeks | PKR 10/item/day | PKR 5,000"""

SH_IL_TOPICS = """- Library orientation
- Using EndNote for reference management
- Using the OPAC
- Bibliography and Citation Management through Open source applications
- Literature Review – Searching and Finding the material
- How to write thesis statement
- APA in Academic Writings
- Using e-journals Effectively
- Using Turnitin for the Scholarly work
- Using RSS in your research life
- eBooks for Research"""

# Whole-chapter replacements
OVERRIDES = {
    ("academic_rules_2026", "9. Policy on Retake Examination"): AR_RETAKE,
}

# Partial replacements: (source_id, chapter) -> list of (start_marker, end_marker, replacement).
# Text from start_marker up to (not including) end_marker is replaced.
SPLICES = {
    ("student_handbook_2026", "VII - LIBRARY SERVICES AND RULES"): [
        ("Library material is issued for the following duration:", "17. ", SH_LIBRARY_TABLE + "\n\n"),
        ("Library orientation | Using EndNote", "Library helps students identify the venue", SH_IL_TOPICS + "\n\n### Publications Venues\n\n"),
    ],
}
