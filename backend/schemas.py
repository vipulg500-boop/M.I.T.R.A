from pydantic import BaseModel, EmailStr
from datetime import date, time, datetime
from typing import Optional, List


# ── Auth ──────────────────────────────────────────────────
class StudentRegister(BaseModel):
    usn: str
    name: str
    email: EmailStr
    password: str
    department_code: str = "CSE"
    semester: int = 4
    section: str = "A"


class StudentLogin(BaseModel):
    usn: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class StudentOut(BaseModel):
    id: int
    usn: str
    name: str
    email: str
    semester: int
    section: str
    department_id: Optional[int]

    class Config:
        from_attributes = True


# ── Exams ─────────────────────────────────────────────────
class SubjectOut(BaseModel):
    id: int
    name: str
    code: str
    credits: int

    class Config:
        from_attributes = True


class ExamOut(BaseModel):
    id: int
    exam_type: str
    exam_date: date
    start_time: time
    end_time: time
    hall: Optional[str]
    max_marks: int
    subject: SubjectOut

    class Config:
        from_attributes = True


class SeatingOut(BaseModel):
    hall: str
    seat_number: str
    exam: ExamOut

    class Config:
        from_attributes = True


# ── Timetable ─────────────────────────────────────────────
class TimetableSlotOut(BaseModel):
    id: int
    day_of_week: str
    period_number: int
    start_time: time
    end_time: time
    room: Optional[str]
    subject: SubjectOut

    class Config:
        from_attributes = True


# ── Faculty ───────────────────────────────────────────────
class FacultyOut(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str]
    designation: Optional[str]
    cabin: Optional[str]

    class Config:
        from_attributes = True


# ── Transport ─────────────────────────────────────────────
class BusStopOut(BaseModel):
    stop_name: str
    stop_order: int
    arrival_time: time

    class Config:
        from_attributes = True


class BusRouteOut(BaseModel):
    id: int
    route_number: str
    route_name: str
    departure_time: time
    return_time: Optional[time]
    driver_name: Optional[str]
    driver_phone: Optional[str]
    stops: List[BusStopOut] = []

    class Config:
        from_attributes = True


# ── Events ────────────────────────────────────────────────
class EventOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    event_date: date
    event_time: Optional[time]
    venue: Optional[str]
    organizer: Optional[str]
    registration_link: Optional[str]

    class Config:
        from_attributes = True


# ── Notifications ─────────────────────────────────────────
class NotificationCreate(BaseModel):
    title: str
    body: str
    target_department_id: Optional[int] = None
    sent_by: str = "Admin"


class NotificationOut(BaseModel):
    id: int
    title: str
    body: str
    sent_at: datetime
    sent_by: Optional[str]

    class Config:
        from_attributes = True
