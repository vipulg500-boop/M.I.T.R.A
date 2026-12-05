import re


def extract_timetable_metadata(pages: list) -> dict:
    """
    Extract semester and section from the first timetable page.

    This is an initial metadata extractor.
    It does not create timetable records or modify the database.
    """

    if not pages:
        return {
            "semester": None,
            "section": None,
            "source_page": None,
            "requires_review": True,
            "reason": "No OCR pages available.",
        }

    page = pages[0]
    text = page.get("text", "")

    # Example formats:
    # Semester/Section: 3rd / A
    # Semester / Section : 3 / A
    pattern = re.compile(
        r"semester\s*/\s*section\s*[:\-]?\s*"
        r"(\d+)(?:st|nd|rd|th)?\s*/?\s*([A-Z])\b",
        re.IGNORECASE,
    )

    match = pattern.search(text)

    if not match:
        return {
            "semester": None,
            "section": None,
            "source_page": page.get("page", 1),
            "requires_review": True,
            "reason": "Semester and section could not be identified.",
        }

    return {
        "semester": int(match.group(1)),
        "section": match.group(2).upper(),
        "source_page": page.get("page", 1),
        "requires_review": True,
    }

def extract_timetable_day_rows(pages: list) -> dict:
    """
    Group timetable subjects by weekday using OCR coordinates.

    Diagnostic only:
    - Does not assign period numbers.
    - Does not create database records.
    - Processes page 1 only.
    """

    if not pages:
        return {}

    page = pages[0]
    blocks = page.get("blocks", [])

    weekdays = [
        "MONDAY",
        "TUESDAY",
        "WEDNESDAY",
        "THURSDAY",
        "FRIDAY",
        "SATURDAY",
    ]

    positioned_blocks = []

    for block in blocks:
        text = block.get("text", "").strip()
        box = block.get("box", [])

        if not text or not box:
            continue

        x = sum(point[0] for point in box) / len(box)
        y = sum(point[1] for point in box) / len(box)

        positioned_blocks.append({
            "text": text,
            "x": round(x),
            "y": round(y),
            "x_min": round(min(point[0] for point in box)),
            "x_max": round(max(point[0] for point in box)),
        })

    day_positions = {}

    for block in positioned_blocks:
        day = block["text"].upper()

        if day in weekdays:
            day_positions[day] = block["y"]

    result = {}

    for day in weekdays:
        if day not in day_positions:
            continue

        day_y = day_positions[day]

        subjects = [
            block
            for block in positioned_blocks
            if (
                block["x"] > 275
                and abs(block["y"] - day_y) <= 12
            )
        ]

        subjects.sort(key=lambda item: item["x"])

        result[day] = [
        {
            "subject": block["text"],
            "x": block["x"],
            "x_min": block["x_min"],
            "x_max": block["x_max"],
        }
        for block in subjects
    ]

    return result

def assign_timetable_periods(day_rows: dict) -> dict:
    """
    Assign timetable subjects to periods using page-1 coordinates.

    Diagnostic only. No database writes.
    """

    # Period centres observed on page 1 of 3cse.pdf.
    period_centres = {
        1: 338,
        2: 454,
        3: 644,
        4: 766,
        5: 965,
        6: 1076,
        7: 1184,
    }

    # Midpoints of merged timetable cells.
    merged_centres = {
        403: [1, 2],
        705: [3, 4],
        1135: [6, 7],
    }

    result = {}

    for day, subjects in day_rows.items():
        assignments = []

        for item in subjects:
            x = item["x"]
            subject = item["subject"].strip()

            periods = None
            inferred_merged = False

            # Detect merged cells first.
            for centre, merged_periods in merged_centres.items():
                if abs(x - centre) <= 12:
                    periods = merged_periods
                    inferred_merged = True
                    break

            # Otherwise assign nearest single period.
            if periods is None:
                nearest_period = min(
                    period_centres,
                    key=lambda p: abs(x - period_centres[p]),
                )

                periods = [nearest_period]

            assignments.append({
                "subject": subject,
                "periods": periods,
                "inferred_merged": inferred_merged,
                "requires_review": True,
            })

        result[day] = assignments

    return result

def validate_period_assignments(period_assignments: dict) -> dict:
    """
    Check each day for missing periods and overlapping assignments.
    Does not modify records or write to the database.
    """

    result = {}

    for day, assignments in period_assignments.items():
        occupied = {}
        overlaps = []

        for item in assignments:
            for period in item["periods"]:
                if period in occupied:
                    overlaps.append({
                        "period": period,
                        "subjects": [
                            occupied[period],
                            item["subject"],
                        ],
                    })
                else:
                    occupied[period] = item["subject"]

        missing = [
            period
            for period in range(1, 8)
            if period not in occupied
        ]

        result[day] = {
            "assigned_periods": sorted(occupied.keys()),
            "missing_periods": missing,
            "overlaps": overlaps,
            "requires_review": bool(missing or overlaps),
        }

    return result

def build_timetable_records(
    metadata: dict,
    period_assignments: dict,
) -> list:
    """
    Convert timetable assignments into structured preview records.

    No database writes.
    """

    period_times = {
        1: ("08:30", "09:25"),
        2: ("09:25", "10:20"),
        3: ("10:40", "11:35"),
        4: ("11:35", "12:30"),
        5: ("13:25", "14:20"),
        6: ("14:20", "15:15"),
        7: ("15:15", "16:10"),
    }

    records = []

    for day, assignments in period_assignments.items():

        for item in assignments:

            subject = item["subject"].strip().upper()

            for period in item["periods"]:

                start_time, end_time = period_times[period]

                records.append({
                    "semester": metadata.get("semester"),
                    "section": metadata.get("section"),
                    "day_of_week": day.capitalize(),
                    "period_number": period,
                    "start_time": start_time,
                    "end_time": end_time,
                    "subject_name": subject,
                    "subject_id": None,
                    "department_id": None,
                    "room": None,
                    "requires_review": True,
                })

    return records

def enrich_timetable_subject_codes(records: list) -> list:
    """
    Attach subject codes extracted from the Section A timetable.

    Does not resolve database IDs or perform database writes.
    """

    subject_codes = {
        "MATHS": "1BMATCS301",
        "OOPS": "1BCS302",
        "DBMS": "1BCS303",
        "OS": "1BCS304",
        "DS": "1BCS305",
        "DS LAB": "1BCSL306",
        "AEC LAB": "1BCSL307A",
        "SOCIETAL PROJECT": "1BSOP308",
    }

    for record in records:
        subject = record["subject_name"].upper().strip()

        record["subject_code"] = subject_codes.get(subject)

        if record["subject_code"] is None:
            record["subject_code_status"] = "unresolved"
        else:
            record["subject_code_status"] = "resolved_from_pdf"

    return records