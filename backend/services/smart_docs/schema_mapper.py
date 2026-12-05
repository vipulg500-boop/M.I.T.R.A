import re
from datetime import datetime
from services.smart_docs.timetable_mapper import (
    extract_timetable_metadata,
    extract_timetable_day_rows,
    assign_timetable_periods,
    validate_period_assignments,
    build_timetable_records,
    enrich_timetable_subject_codes,
)
MONTHS = (
    "January|February|March|April|May|June|July|"
    "August|September|October|November|December"
)

HOLIDAY_PATTERN = re.compile(
    rf"(?m)^\s*(\d+)\s*\.+\s*"
    rf"(\d{{1,2}})(?:st|nd|rd|th)?\s+"
    rf"({MONTHS})\s+(\d{{4}})\s*"
    rf"\((Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\)",
    re.IGNORECASE,
)


def extract_holiday_records(text: str) -> dict:
    """
    Extract holiday dates and reasons from a college circular.

    This produces intermediate structured data.
    It does not write anything to the database.
    """

    matches = list(HOLIDAY_PATTERN.finditer(text))

    records = []

    for index, match in enumerate(matches):
        day = match.group(2)
        month = match.group(3)
        year = match.group(4)

        date_value = datetime.strptime(
            f"{day} {month} {year}",
            "%d %B %Y",
        ).date()

        start = match.end()

        if index + 1 < len(matches):
            end = matches[index + 1].start()
        else:
            end = len(text)

        description = text[start:end].strip()

        # Remove document footer/signature from last entry.
        # Remove signature/footer content before normalizing whitespace.
        description = re.split(
            r"\n\s*(?:PRINCIPAL|Copy\s+to\s*:-?)",
            description,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0].strip()

        # Remove isolated OCR noise immediately before the signature.
        description = re.sub(
            r"\n\s*[A-Z]{1,3}\s*$",
            "",
            description,
        ).strip()

        description = re.sub(
            r"\s+",
            " ",
            description,
        )

        records.append(
            {
                "holiday_date": date_value.isoformat(),
                "description": description,
            }
        )

    return {
        "document_type": "holiday_circular",
        "target_table": None,
        "records": records,
        "record_count": len(records),
        "requires_review": True,
    }

def map_document(
    document_type: str,
    text: str,
    pages: list | None = None,
) -> dict:

    if document_type == "holiday_circular":
        return extract_holiday_records(text)
    if document_type == "class_timetable":

        metadata = extract_timetable_metadata(pages or [])

        day_rows = extract_timetable_day_rows(pages or [])

        period_assignments = assign_timetable_periods(day_rows)

        period_validation = validate_period_assignments(
            period_assignments
        )

        records = build_timetable_records(
            metadata,
            period_assignments,
        )
        records = enrich_timetable_subject_codes(records)

        return {
            "document_type": "class_timetable",
            "target_table": "timetable",
            "records": records,
            "record_count": len(records),
            "metadata": metadata,
            "day_rows": day_rows,
            "period_assignments": period_assignments,
            "period_validation": period_validation,
            "requires_review": True,
            "reason": (
                "Preview records generated. Subject and department "
                "foreign keys are unresolved. No database writes performed."
            ),
        }
    return {
        "document_type": document_type,
        "target_table": None,
        "records": [],
        "record_count": 0,
        "requires_review": True,
        "reason": "Schema mapping is not implemented for this document type.",
    }