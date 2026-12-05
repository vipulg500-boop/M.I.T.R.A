import re
from typing import Any


# ---------------------------------------------------------
# Supported MITRA document categories
# ---------------------------------------------------------

DOCUMENT_RULES = {
        "holiday_circular": {
        "target_table": None,
        "strong_keywords": [
            "college will remain closed",
            "remain closed",
            "compensating holiday",
            "compensatory holiday",
            "holiday circular",
        ],
        "keywords": [
            "holiday",
            "circular",
            "closed",
            "ayudha pooja",
            "vijaya dashami",
            "mahanavami",
        ],
    },

    "exam_schedule": {
        "target_table": "exams",
        "strong_keywords": [
            "exam schedule",
            "examination schedule",
            "exam timetable",
            "examination timetable",
            "exam time table",
            "examination time table",
        ],
        "keywords": [
            "exam",
            "examination",
            "subject",
            "subject code",
            "date",
            "start time",
            "end time",
            "semester",
            "marks",
            "hall",
        ],
    },

    "class_timetable": {
        "target_table": "timetable",
        "strong_keywords": [
            "class timetable",
            "class time table",
            "weekly timetable",
            "weekly time table",
        ],
        "keywords": [
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "period",
            "room",
            "semester",
            "section",
            "subject",
            "faculty",
        ],
    },

    "exam_seating": {
        "target_table": "seating_allocation",
        "strong_keywords": [
            "seating arrangement",
            "seating allocation",
            "exam seating",
            "examination seating",
            "seat allocation",
        ],
        "keywords": [
            "usn",
            "seat number",
            "hall",
            "room",
            "exam",
            "student",
        ],
    },

    "college_event": {
        "target_table": "college_events",
        "strong_keywords": [
            "college event",
            "event registration",
            "register now",
            "registration link",
        ],
        "keywords": [
            "event",
            "venue",
            "organizer",
            "registration",
            "date",
            "time",
            "seminar",
            "workshop",
            "hackathon",
            "fest",
        ],
    },

    "bus_route": {
        "target_table": "bus_routes",
        "strong_keywords": [
            "bus route",
            "transport route",
            "bus schedule",
            "college bus",
        ],
        "keywords": [
            "route number",
            "route",
            "bus",
            "stop",
            "arrival time",
            "departure time",
            "driver",
        ],
    },

    "faculty_information": {
        "target_table": "faculty",
        "strong_keywords": [
            "faculty details",
            "faculty information",
            "faculty directory",
        ],
        "keywords": [
            "faculty",
            "professor",
            "assistant professor",
            "associate professor",
            "designation",
            "department",
            "email",
            "phone",
            "cabin",
        ],
    },

    "subject_information": {
        "target_table": "subjects",
        "strong_keywords": [
            "subject details",
            "subject list",
            "course list",
        ],
        "keywords": [
            "subject code",
            "subject name",
            "credits",
            "semester",
            "department",
        ],
    },
}


# ---------------------------------------------------------
# Content patterns that indicate documents which may be
# academic but are NOT currently DB-ingestion documents.
# ---------------------------------------------------------

NON_INGESTIBLE_PATTERNS = {
    "academic_question_paper": [
        r"\bpart\s+[a-d]\b",
        r"\banswer\s+the\s+following\b",
        r"\bmultiple\s+choice\b",
        r"\bchoose\s+the\s+correct\b",
        r"\bquestion\s+paper\b",
        r"\btranslate\s+the\s+given\b",
        r"\bmarks\s*:\s*\d+",
    ],
}


def _normalise_text(text: str) -> str:
    """Normalize extracted/OCR text for classification."""

    text = text.lower()

    # Convert repeated whitespace/newlines to single spaces.
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def _count_keyword_matches(
    text: str,
    keywords: list[str],
) -> tuple[int, list[str]]:
    """Return count and actual matched keywords."""

    matches = []

    for keyword in keywords:
        if keyword.lower() in text:
            matches.append(keyword)

    return len(matches), matches


def _detect_non_ingestible_document(text: str) -> str | None:
    """
    Detect known college/academic documents that should not
    automatically map into MITRA's structured tables.
    """

    for document_type, patterns in NON_INGESTIBLE_PATTERNS.items():

        matches = 0

        for pattern in patterns:
            if re.search(pattern, text, re.IGNORECASE):
                matches += 1

        # Require more than one signal to avoid rejecting a
        # legitimate document because of one phrase.
        if matches >= 2:
            return document_type

    return None


def classify_document(text: str) -> dict[str, Any]:
    """
    Classify extracted document text against supported
    MITRA ingestion schemas.

    This classifier intentionally prefers uncertainty over
    incorrectly writing data into the database.
    """

    if not text or not text.strip():
        return {
            "relevant": False,
            "document_type": "unknown",
            "target_table": None,
            "confidence": 0.0,
            "reason": "No readable text was available for classification.",
            "requires_review": True,
            "matched_keywords": [],
        }

    normalized = _normalise_text(text)

    # -----------------------------------------------------
    # Check known non-ingestible academic documents first.
    # -----------------------------------------------------

    non_ingestible_type = _detect_non_ingestible_document(
        normalized
    )

    scores = {}

    for document_type, rules in DOCUMENT_RULES.items():

        strong_count, strong_matches = _count_keyword_matches(
            normalized,
            rules["strong_keywords"],
        )

        keyword_count, keyword_matches = _count_keyword_matches(
            normalized,
            rules["keywords"],
        )

        # Strong phrases are much more informative than
        # generic words such as "date" or "semester".
        score = (
            strong_count * 5
            + keyword_count
        )

        scores[document_type] = {
            "score": score,
            "strong_matches": strong_matches,
            "keyword_matches": keyword_matches,
            "target_table": rules["target_table"],
        }

    best_type = max(
        scores,
        key=lambda key: scores[key]["score"],
    )

    best = scores[best_type]
    best_score = best["score"]
    if best_type == "holiday_circular" and best_score >= 6:
        return {
            "relevant": True,
            "document_type": "holiday_circular",
            "target_table": None,
            "confidence": 0.90,
            "reason": (
                "Official college holiday circular detected. "
                "Database mapping is not yet implemented."
            ),
            "requires_review": True,
            "matched_keywords": list(
                dict.fromkeys(
                    best["strong_matches"]
                    + best["keyword_matches"]
                )
            ),
        }

    # -----------------------------------------------------
    # Known academic document but unsupported for DB import.
    # -----------------------------------------------------

    if non_ingestible_type and best_score < 8:
        return {
            "relevant": False,
            "document_type": non_ingestible_type,
            "target_table": None,
            "confidence": 0.90,
            "reason": (
                "The document appears to contain academic content, "
                "but it does not match a supported MITRA structured "
                "data ingestion schema."
            ),
            "requires_review": False,
            "matched_keywords": [],
        }

    # -----------------------------------------------------
    # No meaningful schema match
    # -----------------------------------------------------

    if best_score < 3:
        return {
            "relevant": False,
            "document_type": "unsupported",
            "target_table": None,
            "confidence": 0.80,
            "reason": (
                "The document does not sufficiently match any "
                "supported MITRA ingestion schema."
            ),
            "requires_review": False,
            "matched_keywords": [],
        }

    # -----------------------------------------------------
    # Weak match — don't automatically trust it.
    # -----------------------------------------------------

    if best_score < 6:
        return {
            "relevant": True,
            "document_type": best_type,
            "target_table": best["target_table"],
            "confidence": 0.55,
            "reason": (
                "The document partially matches a MITRA schema, "
                "but the classification is uncertain."
            ),
            "requires_review": True,
            "matched_keywords": best["keyword_matches"],
        }

    # -----------------------------------------------------
    # Strong classification
    # -----------------------------------------------------

    confidence = min(
        0.60 + (best_score * 0.03),
        0.98,
    )

    matched = list(
        dict.fromkeys(
            best["strong_matches"]
            + best["keyword_matches"]
        )
    )

    return {
        "relevant": True,
        "document_type": best_type,
        "target_table": best["target_table"],
        "confidence": round(confidence, 2),
        "reason": (
            f"Document matches the MITRA "
            f"'{best_type}' ingestion schema."
        ),
        "requires_review": False,
        "matched_keywords": matched,
    }