"""
MITRA Dialogflow Webhook — Full DB Retrieval Edition
=====================================================
Now supports querying ALL database tables for any question:

  Faculty:
    "What is the cabin of Dr. Priya?"
    "Contact details of Prof. Ramesh"
    "Email of faculty Sharma"
    "Which department is Dr. Anitha in?"

  Student (personal, requires USN):
    "My USN is 1BM22CS001 — which room is my exam?"
    "What is my timetable for today?"
    "Show my seating allocation"
    "My profile"

  Exams:
    "When is the next CIA?"
    "Show all upcoming exams"
    "Which hall is DBMS exam in?"

  Events / Calendar:
    "When is Utsaha?", "IA1 dates?", "Republic Day?"

  Timetable:
    "Today's classes", "Monday schedule"

  Bus:
    "Bus routes", "Bus via Yelahanka"

  Universal fallback:
    ANY question is parsed and matched across ALL tables.

Intents handled:
  event.search          event.upcoming      event.all
  event.type.holiday    event.type.exam     event.type.project
  exam.internal.next    exam.upcoming.all
  timetable.today       timetable.day
  bus.route.query       bus.stop.search
  faculty.contact       faculty.cabin       faculty.info
  exam.seating          student.profile     student.timetable
  (+ smart universal fallback for everything else)
"""

from fastapi import APIRouter, Request
from sqlalchemy import select, or_
from sqlalchemy.orm import selectinload
from datetime import date, datetime
from typing import Any, Dict
import re

from database import AsyncSessionLocal
from models import (
    Exam, Timetable, BusRoute, BusStop,
    Faculty, CollegeEvent, Student, SeatingAllocation
)

router = APIRouter(prefix="/chatbot", tags=["Chatbot"])

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ─── helpers ──────────────────────────────────────────────────────────────────

def df_response(text: str) -> Dict[str, Any]:
    return {
        "fulfillmentText": text,
        "fulfillmentMessages": [{"text": {"text": [text]}}]
    }

def fmt_date(d: date) -> str:
    return d.strftime("%A, %d %B %Y")

def fmt_date_short(d: date) -> str:
    return d.strftime("%d %b %Y")

def fmt_time(t) -> str:
    return t.strftime("%I:%M %p") if t else "All Day"


# ─── USN extractor ─────────────────────────────────────────────────────────────
# Handles patterns like 1BM22CS001, 1BM23IS045, etc.
USN_PATTERN = re.compile(r'\b[1-9][A-Z]{2}\d{2}[A-Z]{2}\d{3}\b', re.IGNORECASE)

def extract_usn(text: str) -> str:
    """Extract a USN from free text. Returns uppercase USN or empty string."""
    match = USN_PATTERN.search(text)
    return match.group(0).upper() if match else ""


# ─── keyword alias map ────────────────────────────────────────────────────────
EVENT_ALIASES = {
    "utsaha":                  ["UTSAHA"],
    "vaibhava":                ["UTSAHA", "Vaibhava"],
    "technical fest":          ["UTSAHA"],
    "annual fest":             ["UTSAHA"],
    "fest":                    ["UTSAHA"],
    "ia1":                     ["Internal Assessment 1", "IA1"],
    "ia2":                     ["Internal Assessment 2", "IA2"],
    "internal assessment 1":   ["Internal Assessment 1"],
    "internal assessment 2":   ["Internal Assessment 2"],
    "cia1":                    ["Internal Assessment 1"],
    "cia2":                    ["Internal Assessment 2"],
    "internal exam":           ["Internal Assessment"],
    "internal":                ["Internal Assessment"],
    "cca1":                    ["CCA1"],
    "cca2":                    ["CCA2"],
    "cca":                     ["CCA"],
    "major project":           ["Major Project"],
    "project review":          ["Major Project", "Review"],
    "review 0":                ["Review 0"],
    "review i":                ["Review I"],
    "review ii":               ["Review II"],
    "review 1":                ["Review I"],
    "review 2":                ["Review II"],
    "synopsis":                ["Synopsis"],
    "guide allotment":         ["Group Formation"],
    "contineo":                ["Contineo"],
    "marks entry":             ["Contineo"],
    "ia1 marks":               ["IA1 Marks"],
    "ia2 marks":               ["IA2 Marks"],
    "cie":                     ["CIE Marks"],
    "freezing":                ["Freezing"],
    "faculty feedback":        ["Faculty Feedback"],
    "feedback 1":              ["Feedback-1"],
    "feedback 2":              ["Feedback-2"],
    "feedback":                ["Faculty Feedback"],
    "semester start":          ["Commencement"],
    "class start":             ["Commencement"],
    "first day":               ["Commencement"],
    "last day":                ["Last Working Day"],
    "semester end":            ["Last Working Day"],
    "see":                     ["Semester End Examinations"],
    "vtu exam":                ["Semester End Examinations"],
    "course registration":     ["Course Registration"],
    "registration":            ["Course Registration"],
    "drop course":             ["Dropping of Courses"],
    "withdrawal":              ["Withdrawal"],
    "qp scrutiny":             ["QPs Scrutiny"],
    "scrutiny":                ["Scrutiny"],
    "question paper":          ["QPs Scrutiny"],
    "ptm":                     ["Parents Teachers Meeting"],
    "parent teacher":          ["Parents Teachers Meeting"],
    "parents meeting":         ["Parents Teachers Meeting"],
    "pac meeting":             ["PAC Meeting"],
    "republic day":            ["Republic Day"],
    "ugadi":                   ["Ugadi"],
    "good friday":             ["Good Friday"],
    "may day":                 ["May Day"],
    "mahaveer":                ["Mahaveer"],
    "ambedkar":                ["Ambedkar"],
    "basava":                  ["Basava"],
    "holiday":                 ["Day", "Jayanthi", "Friday", "Ugadi"],
    "attendance":              ["Attendance"],
}

# ─── query intent signals ─────────────────────────────────────────────────────
# Keywords that hint which DB table to query first in the universal fallback
FACULTY_SIGNALS    = ["cabin", "office", "room", "faculty", "professor", "prof", "dr.",
                      "lecturer", "hod", "department", "contact", "email", "phone",
                      "designation", "who teaches", "sir", "madam", "mam"]
STUDENT_SIGNALS    = ["my", "usn", "student", "seating", "seat", "roll", "admission",
                      "batch", "section", "semester", "cgpa", "sgpa", "attendance"]
EXAM_SIGNALS       = ["exam", "cia", "test", "assessment", "hall", "paper", "schedule",
                      "seating", "allocation", "seat number", "hall number"]
TIMETABLE_SIGNALS  = ["class", "period", "schedule", "timetable", "time table",
                      "today", "monday", "tuesday", "wednesday", "thursday",
                      "friday", "saturday", "lecture", "lab"]
BUS_SIGNALS        = ["bus", "route", "stop", "transport", "pickup", "drop",
                      "timing", "departure"]


def detect_query_type(text: str) -> str:
    """Return the most likely DB category for a free-text query."""
    t = text.lower()
    scores = {
        "faculty":   sum(1 for s in FACULTY_SIGNALS   if s in t),
        "student":   sum(1 for s in STUDENT_SIGNALS   if s in t),
        "exam":      sum(1 for s in EXAM_SIGNALS      if s in t),
        "timetable": sum(1 for s in TIMETABLE_SIGNALS if s in t),
        "bus":       sum(1 for s in BUS_SIGNALS        if s in t),
    }
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "event"


def extract_search_terms(text: str) -> list:
    t = text.lower().strip()
    fillers = ["when is", "when are", "what is", "what date", "date of",
               "tell me", "show me", "find", "the", "?", "please", "about"]
    for f in fillers:
        t = t.replace(f, " ")
    t = t.strip()
    for alias, keywords in EVENT_ALIASES.items():
        if alias in t:
            return keywords
    words = [w for w in t.split() if len(w) > 2]
    return words if words else [t]


def extract_faculty_name(text: str) -> str:
    """
    Extract likely faculty name from a free-text query.
    Strips common filler words and titles to isolate the name.
    """
    t = text.lower()
    filler = [
        "what is the cabin of", "where is the cabin of",
        "cabin of", "office of", "room of", "contact of",
        "email of", "phone of", "details of", "info of",
        "tell me about", "who is", "find faculty", "find professor",
        "find prof", "find dr", "search faculty",
        "what is", "where is", "details", "contact", "cabin",
        "faculty", "professor", "prof", "dr.", "dr ", "mr.", "mr ",
        "ms.", "ms ", "mrs.", "mrs ", "sir", "mam", "madam",
        "?", "please", "the",
    ]
    for f in sorted(filler, key=len, reverse=True):
        t = t.replace(f, " ")
    return t.strip()


# ─── DB search helpers ────────────────────────────────────────────────────────

async def search_events_by_keywords(db, keywords: list) -> list:
    conditions = []
    for kw in keywords:
        conditions.append(CollegeEvent.title.ilike(f"%{kw}%"))
        conditions.append(CollegeEvent.description.ilike(f"%{kw}%"))
    r = await db.execute(
        select(CollegeEvent)
        .where(or_(*conditions))
        .order_by(CollegeEvent.event_date)
    )
    return r.scalars().all()


async def search_faculty(db, name: str) -> list:
    """Search faculty by name (partial, case-insensitive)."""
    r = await db.execute(
        select(Faculty).where(
            or_(
                Faculty.name.ilike(f"%{name}%"),
                Faculty.email.ilike(f"%{name}%"),
                Faculty.department.ilike(f"%{name}%"),
            )
        ).order_by(Faculty.name)
    )
    return r.scalars().all()


async def search_exams_by_subject(db, keyword: str) -> list:
    """Search upcoming exams by subject name keyword."""
    r = await db.execute(
        select(Exam)
        .where(Exam.exam_date >= date.today())
        .options(selectinload(Exam.subject))
        .order_by(Exam.exam_date)
    )
    exams = r.scalars().all()
    kw = keyword.lower()
    return [e for e in exams if kw in e.subject.name.lower() or kw in e.exam_type.lower()]


# ─── format helpers ──────────────────────────────────────────────────────────

def format_faculty_full(f: Faculty) -> str:
    lines = [f"👩‍🏫 {f.name}"]
    if f.designation:  lines.append(f"🏷️  {f.designation}")
    if f.department:   lines.append(f"🏫  {f.department}")
    if f.cabin:        lines.append(f"🚪  Cabin: {f.cabin}")
    if f.email:        lines.append(f"📧  {f.email}")
    if f.phone:        lines.append(f"📞  {f.phone}")
    return "\n".join(lines)


def format_events_response(events: list, query: str = "") -> str:
    if not events:
        return (
            f"🔍 No events found for '{query}'.\n\n"
            "Try asking:\n"
            "• When is Utsaha?\n• IA1 dates?\n• Faculty Feedback date?\n"
            "• Republic Day?\n• Major Project Review?"
        )
    if len(events) == 1:
        ev = events[0]
        lines = [f"📅 {ev.title}"]
        lines.append(f"📆 {fmt_date(ev.event_date)}")
        if ev.event_time:
            lines.append(f"🕐 {fmt_time(ev.event_time)}")
        if ev.venue:
            lines.append(f"📍 {ev.venue}")
        if ev.organizer:
            lines.append(f"👤 {ev.organizer}")
        if ev.description and len(ev.description) > 10:
            lines.append(f"\nℹ️ {ev.description}")
        return "\n".join(lines)
    lines = [f"📅 Found {len(events)} result(s):"]
    for ev in events:
        lines.append(
            f"\n• {ev.title}\n"
            f"  📆 {fmt_date_short(ev.event_date)}"
            + (f"  📍 {ev.venue}" if ev.venue else "")
        )
    return "\n".join(lines)


# ─── universal fallback across ALL tables ────────────────────────────────────

async def universal_query(db, query_text: str, usn: str = "") -> str:
    """
    Smart fallback: detects what the user is asking about and
    queries the right DB table(s). Searches Faculty, Student,
    Exam, Timetable, BusStop, and CollegeEvent.
    """
    q = query_text.strip()
    category = detect_query_type(q)

    # ── Faculty queries ──────────────────────────────────────────
    if category == "faculty":
        name = extract_faculty_name(q)
        if len(name) >= 2:
            flist = await search_faculty(db, name)
            if flist:
                if len(flist) == 1:
                    return format_faculty_full(flist[0])
                lines = [f"👩‍🏫 Found {len(flist)} faculty matching '{name}':"]
                for f in flist:
                    lines.append(
                        f"\n• {f.name}"
                        + (f" ({f.designation})" if f.designation else "")
                        + (f"\n  🚪 Cabin: {f.cabin}" if f.cabin else "")
                        + (f"\n  📧 {f.email}" if f.email else "")
                    )
                return "\n".join(lines)
        # Try broader search with raw words
        words = [w for w in q.split() if len(w) > 3 and w.lower() not in
                 ["what", "where", "when", "who", "cabin", "room", "office",
                  "faculty", "professor", "contact", "email", "phone"]]
        for word in words:
            flist = await search_faculty(db, word)
            if flist:
                return format_faculty_full(flist[0])
        return "🔍 Faculty not found. Try: 'cabin of Dr. Priya' or 'contact of Prof. Ramesh'"

    # ── Student / personal queries ───────────────────────────────
    if category == "student":
        # Try to get USN from parameter first, then extract from free text
        resolved_usn = usn or extract_usn(q)
        if not resolved_usn:
            return (
                "🔍 Please include your USN in the question.\n"
                "Example: 'My USN is 1BM22CS001 — show my seating'"
            )
        r = await db.execute(select(Student).where(Student.usn == resolved_usn.upper()))
        student = r.scalar_one_or_none()
        if not student:
            return f"❌ Student with USN {resolved_usn} not found."

        # Seating / exam room query?
        if any(w in q.lower() for w in ["seat", "hall", "room", "exam room", "where", "allocation"]):
            r2 = await db.execute(
                select(SeatingAllocation)
                .where(SeatingAllocation.student_id == student.id)
                .options(selectinload(SeatingAllocation.exam).selectinload(Exam.subject))
            )
            allocs = r2.scalars().all()
            if not allocs:
                return f"ℹ️ No seating allocation found yet for {student.name}."
            lines = [f"💺 Seating Allocation — {student.name} ({resolved_usn}):"]
            for a in allocs:
                lines.append(
                    f"\n• {a.exam.subject.name} ({a.exam.exam_type})\n"
                    f"  📆 {fmt_date_short(a.exam.exam_date)}\n"
                    f"  🏛️  Hall: {a.hall}   💺 Seat: {a.seat_number}"
                )
            return "\n".join(lines)

        # General profile
        lines = [
            f"👤 {student.name}",
            f"🎓 USN: {student.usn}",
        ]
        if hasattr(student, "department") and student.department:
            lines.append(f"🏫 Dept: {student.department}")
        if hasattr(student, "semester") and student.semester:
            lines.append(f"📚 Semester: {student.semester}")
        if hasattr(student, "section") and student.section:
            lines.append(f"🔤 Section: {student.section}")
        if hasattr(student, "email") and student.email:
            lines.append(f"📧 {student.email}")
        return "\n".join(lines)

    # ── Exam queries ─────────────────────────────────────────────
    if category == "exam":
        # Check if it's a personal seating query
        resolved_usn = usn or extract_usn(q)
        if resolved_usn and any(w in q.lower() for w in ["my", "seat", "hall", "room"]):
            r = await db.execute(select(Student).where(Student.usn == resolved_usn.upper()))
            student = r.scalar_one_or_none()
            if student:
                r2 = await db.execute(
                    select(SeatingAllocation)
                    .where(SeatingAllocation.student_id == student.id)
                    .options(selectinload(SeatingAllocation.exam).selectinload(Exam.subject))
                )
                allocs = r2.scalars().all()
                if allocs:
                    lines = [f"💺 Seating — {student.name} ({resolved_usn}):"]
                    for a in allocs:
                        lines.append(
                            f"\n• {a.exam.subject.name} ({a.exam.exam_type})\n"
                            f"  📆 {fmt_date_short(a.exam.exam_date)}\n"
                            f"  🏛️  Hall: {a.hall}   💺 Seat: {a.seat_number}"
                        )
                    return "\n".join(lines)

        # General upcoming exams
        r = await db.execute(
            select(Exam)
            .where(Exam.exam_date >= date.today())
            .options(selectinload(Exam.subject))
            .order_by(Exam.exam_date).limit(10)
        )
        exams = r.scalars().all()
        # Try to filter by subject keyword
        words = [w for w in q.lower().split()
                 if len(w) > 3 and w not in ["exam", "test", "when", "what", "hall", "room", "seat"]]
        if words and exams:
            filtered = [e for e in exams if any(w in e.subject.name.lower() for w in words)]
            if filtered:
                exams = filtered
        if not exams:
            return "No upcoming exams found."
        lines = ["📋 Upcoming Exams:"]
        for e in exams:
            lines.append(
                f"\n• {e.subject.name} ({e.exam_type})\n"
                f"  📆 {fmt_date_short(e.exam_date)}  "
                f"🕐 {fmt_time(e.start_time)}–{fmt_time(e.end_time)}  "
                f"🏛️ {e.hall or 'TBD'}"
            )
        return "\n".join(lines)

    # ── Timetable queries ────────────────────────────────────────
    if category == "timetable":
        day = None
        for d in DAYS:
            if d.lower() in q.lower():
                day = d
                break
        if not day:
            day = DAYS[datetime.now().weekday()]
        r = await db.execute(
            select(Timetable).where(Timetable.day_of_week == day)
            .options(selectinload(Timetable.subject))
            .order_by(Timetable.period_number)
        )
        slots = r.scalars().all()
        if not slots:
            return f"No classes scheduled for {day}."
        lines = [f"📅 {day}'s Schedule:"]
        for s in slots:
            lines.append(
                f"• P{s.period_number}: {s.subject.name} "
                f"({fmt_time(s.start_time)}–{fmt_time(s.end_time)}) "
                f"| {s.room or 'TBD'}"
            )
        return "\n".join(lines)

    # ── Bus queries ──────────────────────────────────────────────
    if category == "bus":
        words = [w for w in q.split() if len(w) > 3 and w.lower()
                 not in ["bus", "route", "stop", "which", "what", "where", "find"]]
        if words:
            stop_kw = words[0]
            r = await db.execute(select(BusStop).where(BusStop.stop_name.ilike(f"%{stop_kw}%")))
            stops = r.scalars().all()
            if stops:
                rids = list({s.route_id for s in stops})
                r2 = await db.execute(select(BusRoute).where(BusRoute.id.in_(rids)))
                routes = r2.scalars().all()
                return "🚌 Buses via '" + stop_kw + "': " + ", ".join(
                    f"Route {rt.route_number} ({rt.route_name})" for rt in routes
                )
        r = await db.execute(select(BusRoute).options(selectinload(BusRoute.stops)))
        routes = r.scalars().all()
        if not routes:
            return "No bus routes found."
        lines = ["🚌 BMSIT Bus Routes:"]
        for rt in routes:
            lines.append(f"• Route {rt.route_number}: {rt.route_name} — Departs {fmt_time(rt.departure_time)}")
        return "\n".join(lines)

    # ── Default: event keyword search ────────────────────────────
    terms  = extract_search_terms(q)
    events = await search_events_by_keywords(db, terms)
    if events:
        return format_events_response(events, q)

    return (
        "🤔 I couldn't find specific data for your query.\n\n"
        "Try being more specific:\n"
        "• 'Cabin of Dr. Priya Sharma'\n"
        "• 'My USN is 1BM22CS001 — which room is my exam?'\n"
        "• 'DBMS exam hall'\n"
        "• 'When is IA1?'\n"
        "• 'Monday timetable'\n"
        "• 'Bus via Yelahanka'"
    )


# ─── main webhook ─────────────────────────────────────────────────────────────

@router.post("/webhook")
async def dialogflow_webhook(request: Request):
    body        = await request.json()
    qr          = body.get("queryResult", {})
    intent_name = qr.get("intent", {}).get("displayName", "")
    parameters  = qr.get("parameters", {})
    query_text  = qr.get("queryText", "")

    # USN: from explicit parameter OR extracted from free text
    usn = parameters.get("usn", "") or extract_usn(query_text)

    async with AsyncSessionLocal() as db:

        # ── event.search ───────────────────────────────────────────
        if intent_name == "event.search":
            kw     = parameters.get("event-keyword", "") or query_text
            terms  = extract_search_terms(kw)
            events = await search_events_by_keywords(db, terms)
            return df_response(format_events_response(events, kw))

        # ── event.upcoming ─────────────────────────────────────────
        elif intent_name == "event.upcoming":
            r = await db.execute(
                select(CollegeEvent)
                .where(CollegeEvent.event_date >= date.today())
                .order_by(CollegeEvent.event_date).limit(5)
            )
            events = r.scalars().all()
            if not events:
                return df_response("No upcoming events in the BMSIT calendar.")
            lines = ["🎓 Upcoming Events — VI Sem 2025-26:"]
            for ev in events:
                lines.append(f"\n• {ev.title}\n  📆 {fmt_date_short(ev.event_date)}"
                             + (f"  📍 {ev.venue}" if ev.venue else ""))
            return df_response("\n".join(lines))

        # ── event.all ──────────────────────────────────────────────
        elif intent_name == "event.all":
            r = await db.execute(select(CollegeEvent).order_by(CollegeEvent.event_date))
            events = r.scalars().all()
            lines  = ["📋 BMSIT VI Semester Calendar 2025-26:"]
            cur_month = None
            for ev in events:
                month = ev.event_date.strftime("%B %Y")
                if month != cur_month:
                    lines.append(f"\n── {month} ──")
                    cur_month = month
                lines.append(f"• {fmt_date_short(ev.event_date)}: {ev.title}")
            return df_response("\n".join(lines))

        # ── event.type.holiday ─────────────────────────────────────
        elif intent_name == "event.type.holiday":
            hl = ["Republic Day","Ugadi","Good Friday","Mahaveer","Ambedkar","Basava","May Day"]
            conds = [CollegeEvent.title.ilike(f"%{h}%") for h in hl]
            r = await db.execute(
                select(CollegeEvent).where(or_(*conds)).order_by(CollegeEvent.event_date)
            )
            events = r.scalars().all()
            lines = ["🏖️ Public Holidays — VI Sem 2025-26:"]
            for ev in events:
                lines.append(f"• {fmt_date_short(ev.event_date)}: {ev.title}")
            return df_response("\n".join(lines))

        # ── event.type.exam ────────────────────────────────────────
        elif intent_name == "event.type.exam":
            kws = ["Internal Assessment","CCA","Evaluation","Scrutiny","Semester End"]
            conds = [CollegeEvent.title.ilike(f"%{k}%") for k in kws]
            r = await db.execute(
                select(CollegeEvent).where(or_(*conds)).order_by(CollegeEvent.event_date)
            )
            events = r.scalars().all()
            lines = ["📝 Assessment Events — VI Sem 2025-26:"]
            for ev in events:
                lines.append(f"• {fmt_date_short(ev.event_date)}: {ev.title}")
            return df_response("\n".join(lines))

        # ── event.type.project ─────────────────────────────────────
        elif intent_name == "event.type.project":
            r = await db.execute(
                select(CollegeEvent)
                .where(CollegeEvent.title.ilike("%Major Project%"))
                .order_by(CollegeEvent.event_date)
            )
            events = r.scalars().all()
            lines  = ["🔬 Major Project Timeline — VI Sem 2025-26:"]
            for ev in events:
                lines.append(f"• {fmt_date_short(ev.event_date)}: {ev.title}")
            return df_response("\n".join(lines))

        # ── exam.internal.next ─────────────────────────────────────
        elif intent_name == "exam.internal.next":
            r = await db.execute(
                select(Exam)
                .where(Exam.exam_date >= date.today(), Exam.exam_type.like("CIA%"))
                .options(selectinload(Exam.subject))
                .order_by(Exam.exam_date).limit(1)
            )
            exam = r.scalar_one_or_none()
            if exam:
                return df_response(
                    f"📝 Next CIA: {exam.exam_type} — {exam.subject.name}\n"
                    f"📆 {fmt_date(exam.exam_date)}\n"
                    f"🕐 {fmt_time(exam.start_time)} – {fmt_time(exam.end_time)}\n"
                    f"🏛️ {exam.hall or 'TBD'}"
                )
            events = await search_events_by_keywords(db, ["Internal Assessment"])
            upcoming = [e for e in events if e.event_date >= date.today()]
            if upcoming:
                ev = upcoming[0]
                return df_response(
                    f"📝 {ev.title}\n📆 {fmt_date(ev.event_date)}\n"
                    f"📍 {ev.venue or 'Examination Halls'}"
                )
            return df_response("No upcoming internal assessments found.")

        # ── exam.upcoming.all ──────────────────────────────────────
        elif intent_name == "exam.upcoming.all":
            r = await db.execute(
                select(Exam)
                .where(Exam.exam_date >= date.today())
                .options(selectinload(Exam.subject))
                .order_by(Exam.exam_date).limit(10)
            )
            exams = r.scalars().all()
            if not exams:
                events = await search_events_by_keywords(db, ["Internal Assessment","Semester End"])
                upcoming = [e for e in events if e.event_date >= date.today()]
                if upcoming:
                    lines = ["📋 Upcoming Assessments (CoE Calendar):"]
                    for ev in upcoming:
                        lines.append(f"• {fmt_date_short(ev.event_date)}: {ev.title}")
                    return df_response("\n".join(lines))
                return df_response("No upcoming exams found.")
            lines = ["📋 Upcoming Exams:"]
            for e in exams:
                lines.append(
                    f"\n• {e.subject.name} ({e.exam_type})\n"
                    f"  📆 {fmt_date_short(e.exam_date)}  "
                    f"🕐 {fmt_time(e.start_time)}–{fmt_time(e.end_time)}  "
                    f"🏛️ {e.hall or 'TBD'}"
                )
            return df_response("\n".join(lines))

        # ── timetable.today ────────────────────────────────────────
        elif intent_name == "timetable.today":
            today_name = DAYS[datetime.now().weekday()]
            r = await db.execute(
                select(Timetable).where(Timetable.day_of_week == today_name)
                .options(selectinload(Timetable.subject))
                .order_by(Timetable.period_number).limit(10)
            )
            slots = r.scalars().all()
            if not slots:
                return df_response(f"No classes scheduled for today ({today_name}).")
            lines = [f"📅 Today's Schedule ({today_name}):"]
            for s in slots:
                lines.append(
                    f"• P{s.period_number}: {s.subject.name} "
                    f"({fmt_time(s.start_time)}–{fmt_time(s.end_time)}) "
                    f"| {s.room or 'TBD'}"
                )
            return df_response("\n".join(lines))

        # ── timetable.day ──────────────────────────────────────────
        elif intent_name == "timetable.day":
            day_param = parameters.get("day-of-week", "")
            if isinstance(day_param, dict):
                day_param = day_param.get("original", "")
            day = day_param.strip().capitalize() if day_param else DAYS[datetime.now().weekday()]
            r = await db.execute(
                select(Timetable).where(Timetable.day_of_week == day)
                .options(selectinload(Timetable.subject))
                .order_by(Timetable.period_number)
            )
            slots = r.scalars().all()
            if not slots:
                return df_response(f"No classes on {day}.")
            lines = [f"📅 {day}'s Schedule:"]
            for s in slots:
                lines.append(f"• P{s.period_number}: {s.subject.name} ({fmt_time(s.start_time)}–{fmt_time(s.end_time)})")
            return df_response("\n".join(lines))

        # ── bus.route.query ────────────────────────────────────────
        elif intent_name == "bus.route.query":
            r = await db.execute(select(BusRoute).options(selectinload(BusRoute.stops)))
            routes = r.scalars().all()
            if not routes:
                return df_response("No bus routes found.")
            lines = ["🚌 BMSIT Bus Routes:"]
            for rt in routes:
                lines.append(f"• Route {rt.route_number}: {rt.route_name} — Departs {fmt_time(rt.departure_time)}")
            return df_response("\n".join(lines))

        # ── bus.stop.search ────────────────────────────────────────
        elif intent_name == "bus.stop.search":
            stop_name = parameters.get("bus-stop", "")
            if not stop_name:
                return df_response("Which stop are you looking for?")
            r = await db.execute(select(BusStop).where(BusStop.stop_name.ilike(f"%{stop_name}%")))
            stops = r.scalars().all()
            if not stops:
                return df_response(f"No buses found via '{stop_name}'.")
            rids = list({s.route_id for s in stops})
            r2   = await db.execute(select(BusRoute).where(BusRoute.id.in_(rids)))
            routes = r2.scalars().all()
            return df_response(f"🚌 Buses via '{stop_name}': " + ", ".join(f"Route {rt.route_number}" for rt in routes))

        # ── faculty.contact  /  faculty.info ──────────────────────
        # Returns full details: name, designation, dept, cabin, email, phone
        elif intent_name in ("faculty.contact", "faculty.info"):
            name = parameters.get("faculty-name", "") or extract_faculty_name(query_text)
            if not name:
                return df_response("Please provide the faculty name.")
            flist = await search_faculty(db, name)
            if not flist:
                return df_response(f"Faculty '{name}' not found.")
            if len(flist) == 1:
                return df_response(format_faculty_full(flist[0]))
            lines = [f"👩‍🏫 Found {len(flist)} matching faculty:"]
            for f in flist[:5]:
                lines.append(
                    f"\n• {f.name}"
                    + (f" — {f.designation}" if f.designation else "")
                    + (f"\n  🚪 Cabin: {f.cabin}" if f.cabin else "")
                )
            return df_response("\n".join(lines))

        # ── faculty.cabin (NEW) ────────────────────────────────────
        # Dedicated intent for cabin/office room queries
        elif intent_name == "faculty.cabin":
            name = parameters.get("faculty-name", "") or extract_faculty_name(query_text)
            if not name:
                return df_response("Which faculty's cabin are you looking for?")
            flist = await search_faculty(db, name)
            if not flist:
                return df_response(f"Faculty '{name}' not found.")
            f = flist[0]
            cabin_info = f.cabin or "Cabin information not available"
            return df_response(
                f"🚪 {f.name}'s Cabin: {cabin_info}\n"
                + (f"🏫 Department: {f.department}" if f.department else "")
            )

        # ── exam.seating ───────────────────────────────────────────
        elif intent_name == "exam.seating":
            if not usn:
                return df_response(
                    "Please provide your USN.\n"
                    "Example: 'My USN is 1BM22CS001 — show my seating'"
                )
            r = await db.execute(select(Student).where(Student.usn == usn.upper()))
            student = r.scalar_one_or_none()
            if not student:
                return df_response(f"Student {usn} not found.")
            r2 = await db.execute(
                select(SeatingAllocation)
                .where(SeatingAllocation.student_id == student.id)
                .options(selectinload(SeatingAllocation.exam).selectinload(Exam.subject))
            )
            allocs = r2.scalars().all()
            if not allocs:
                return df_response("No seating allocation found yet.")
            lines = [f"💺 Seating for {student.name} ({usn}):"]
            for a in allocs:
                lines.append(
                    f"\n• {a.exam.subject.name} ({a.exam.exam_type})\n"
                    f"  📆 {fmt_date_short(a.exam.exam_date)}\n"
                    f"  🏛️  Hall: {a.hall}   💺 Seat: {a.seat_number}"
                )
            return df_response("\n".join(lines))

        # ── student.profile (NEW) ──────────────────────────────────
        elif intent_name == "student.profile":
            if not usn:
                return df_response(
                    "Please include your USN.\n"
                    "Example: 'profile of 1BM22CS001'"
                )
            r = await db.execute(select(Student).where(Student.usn == usn.upper()))
            student = r.scalar_one_or_none()
            if not student:
                return df_response(f"Student {usn} not found.")
            lines = [f"👤 {student.name}", f"🎓 USN: {student.usn}"]
            for attr, label in [("department","🏫 Dept"), ("semester","📚 Semester"),
                                  ("section","🔤 Section"), ("email","📧 Email"),
                                  ("phone","📞 Phone"), ("batch","📅 Batch")]:
                val = getattr(student, attr, None)
                if val:
                    lines.append(f"{label}: {val}")
            return df_response("\n".join(lines))

        # ── student.timetable (NEW) ────────────────────────────────
        # Student-specific timetable (filtered by section if available)
        elif intent_name == "student.timetable":
            day_param = parameters.get("day-of-week", "")
            if isinstance(day_param, dict):
                day_param = day_param.get("original", "")
            day = day_param.strip().capitalize() if day_param else DAYS[datetime.now().weekday()]

            query = select(Timetable).where(Timetable.day_of_week == day)

            # If student USN is given, try filtering by their section
            if usn:
                r = await db.execute(select(Student).where(Student.usn == usn.upper()))
                student = r.scalar_one_or_none()
                if student and hasattr(student, "section") and student.section:
                    query = query.where(Timetable.section == student.section)

            r = await db.execute(
                query.options(selectinload(Timetable.subject)).order_by(Timetable.period_number)
            )
            slots = r.scalars().all()
            if not slots:
                return df_response(f"No classes found for {day}.")
            lines = [f"📅 {day}'s Schedule:"]
            for s in slots:
                lines.append(
                    f"• P{s.period_number}: {s.subject.name} "
                    f"({fmt_time(s.start_time)}–{fmt_time(s.end_time)}) "
                    f"| {s.room or 'TBD'}"
                )
            return df_response("\n".join(lines))

        # ── DEFAULT — universal smart fallback across ALL tables ───
        else:
            if query_text and len(query_text) > 3:
                result = await universal_query(db, query_text, usn)
                return df_response(result)

            return df_response(
                "Hi! I'm MITRA 🤖 — BMSIT Smart Campus Assistant\n"
                "VI Semester 2025-26 (EVEN)\n\n"
                "Ask me anything:\n"
                "🚪 'Cabin of Dr. Priya?'\n"
                "💺 'USN 1BM22CS001 — which room is my exam?'\n"
                "📅 'When is Utsaha?'\n"
                "📝 'IA1 dates?'\n"
                "🚌 'Bus routes?'\n"
                "📋 'Show full calendar'\n"
                "🎉 'List all holidays'"
            )


# ─── direct keyword search endpoint ───────────────────────────────────────────
@router.get("/search")
async def search_events_direct(q: str):
    """GET /chatbot/search?q=utsaha — used by frontend search bar"""
    async with AsyncSessionLocal() as db:
        terms  = extract_search_terms(q)
        events = await search_events_by_keywords(db, terms)
        return {
            "query":  q,
            "terms":  terms,
            "count":  len(events),
            "events": [
                {
                    "id":          ev.id,
                    "title":       ev.title,
                    "description": ev.description,
                    "event_date":  ev.event_date.isoformat(),
                    "event_time":  ev.event_time.strftime("%H:%M") if ev.event_time else None,
                    "venue":       ev.venue,
                    "organizer":   ev.organizer,
                }
                for ev in events
            ]
        }


# ─── universal search endpoint (NEW) ─────────────────────────────────────────
@router.get("/ask")
async def ask_anything(q: str, usn: str = ""):
    """
    GET /chatbot/ask?q=cabin+of+Dr.+Priya&usn=1BM22CS001
    Universal endpoint — searches ALL tables and returns a plain-text answer.
    Useful for direct frontend integration without Dialogflow.
    """
    async with AsyncSessionLocal() as db:
        resolved_usn = usn or extract_usn(q)
        answer = await universal_query(db, q, resolved_usn)
        return {"query": q, "usn": resolved_usn or None, "answer": answer}


# ─── dashboard stats endpoint ──────────────────────────────────────────────────
@router.get("/dashboard-stats")
async def dashboard_stats():
    """GET /chatbot/dashboard-stats — live stats for the frontend dashboard"""
    today = date.today()
    async with AsyncSessionLocal() as db:
        r_all = await db.execute(select(CollegeEvent))
        all_events = r_all.scalars().all()

        upcoming = [e for e in all_events if e.event_date >= today]
        past     = [e for e in all_events if e.event_date <  today]

        holiday_kw  = ["Day", "Jayanthi", "Friday", "Ugadi"]
        holidays    = [e for e in upcoming if any(k.lower() in e.title.lower() for k in holiday_kw)]

        assess_kw   = ["Internal Assessment", "CCA", "Semester End"]
        assessments = [e for e in upcoming if any(k.lower() in e.title.lower() for k in assess_kw)]

        days_to_next_assess = (assessments[0].event_date - today).days if assessments else None

        sem_end = next((e for e in all_events if "Last Working Day" in e.title), None)
        days_to_sem_end = (sem_end.event_date - today).days if sem_end else None

        utsaha = next((e for e in all_events if "UTSAHA" in e.title.upper()), None)

        return {
            "total_events":            len(all_events),
            "upcoming_events":         len(upcoming),
            "past_events":             len(past),
            "upcoming_holidays":       len(holidays),
            "upcoming_assessments":    len(assessments),
            "days_to_next_assessment": days_to_next_assess,
            "days_to_semester_end":    days_to_sem_end,
            "next_event":  {
                "title":     upcoming[0].title,
                "date":      upcoming[0].event_date.isoformat(),
                "venue":     upcoming[0].venue,
                "organizer": upcoming[0].organizer,
            } if upcoming else None,
            "next_assessment": {
                "title": assessments[0].title,
                "date":  assessments[0].event_date.isoformat(),
            } if assessments else None,
            "utsaha": {
                "title":       utsaha.title,
                "date":        utsaha.event_date.isoformat(),
                "description": utsaha.description,
                "venue":       utsaha.venue,
            } if utsaha else None,
            "semester_end": {
                "date": sem_end.event_date.isoformat(),
            } if sem_end else None,
        }