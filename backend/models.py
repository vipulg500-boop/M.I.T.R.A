from sqlalchemy import (
    Column, Integer, String, Text, Date, Time, DateTime, JSON,
    ForeignKey, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
from datetime import datetime, timezone

class Department(Base):
    __tablename__ = "departments"
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(10), unique=True, nullable=False)

    students  = relationship("Student", back_populates="department")
    subjects  = relationship("Subject", back_populates="department")
    exams     = relationship("Exam", back_populates="department")
    timetable = relationship("Timetable", back_populates="department")
    faculty   = relationship("Faculty", back_populates="department")


class Student(Base):
    __tablename__ = "students"
    id            = Column(Integer, primary_key=True)
    usn           = Column(String(20), unique=True, nullable=False)
    name          = Column(String(100), nullable=False)
    email         = Column(String(100), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"))
    semester      = Column(Integer, default=1)
    section       = Column(String(5), default="A")
    created_at    = Column(DateTime(timezone=True), server_default=func.now())

    department        = relationship("Department", back_populates="students")
    seating_allocations = relationship("SeatingAllocation", back_populates="student")


class Subject(Base):
    __tablename__ = "subjects"
    id            = Column(Integer, primary_key=True)
    name          = Column(String(150), nullable=False)
    code          = Column(String(20), unique=True, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"))
    semester      = Column(Integer, nullable=False)
    credits       = Column(Integer, default=4)

    department      = relationship("Department", back_populates="subjects")
    exams           = relationship("Exam", back_populates="subject")
    timetable_slots = relationship("Timetable", back_populates="subject")
    faculty_links   = relationship("SubjectFaculty", back_populates="subject")


class Exam(Base):
    __tablename__ = "exams"
    id            = Column(Integer, primary_key=True)
    subject_id    = Column(Integer, ForeignKey("subjects.id"))
    exam_type     = Column(String(50), nullable=False)
    exam_date     = Column(Date, nullable=False)
    start_time    = Column(Time, nullable=False)
    end_time      = Column(Time, nullable=False)
    hall          = Column(String(50))
    max_marks     = Column(Integer, default=50)
    semester      = Column(Integer, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"))
    created_at    = Column(DateTime(timezone=True), server_default=func.now())

    subject    = relationship("Subject", back_populates="exams")
    department = relationship("Department", back_populates="exams")
    seating    = relationship("SeatingAllocation", back_populates="exam")


class Timetable(Base):
    __tablename__ = "timetable"
    id            = Column(Integer, primary_key=True)
    subject_id    = Column(Integer, ForeignKey("subjects.id"))
    department_id = Column(Integer, ForeignKey("departments.id"))
    semester      = Column(Integer, nullable=False)
    section       = Column(String(5), default="A")
    day_of_week   = Column(String(15), nullable=False)
    period_number = Column(Integer, nullable=False)
    start_time    = Column(Time, nullable=False)
    end_time      = Column(Time, nullable=False)
    room          = Column(String(20))

    subject    = relationship("Subject", back_populates="timetable_slots")
    department = relationship("Department", back_populates="timetable")


class Faculty(Base):
    __tablename__ = "faculty"
    id            = Column(Integer, primary_key=True)
    name          = Column(String(100), nullable=False)
    email         = Column(String(100), unique=True, nullable=False)
    phone         = Column(String(15))
    department_id = Column(Integer, ForeignKey("departments.id"))
    designation   = Column(String(100))
    cabin         = Column(String(20))

    department    = relationship("Department", back_populates="faculty")
    subject_links = relationship("SubjectFaculty", back_populates="faculty")


class SubjectFaculty(Base):
    __tablename__ = "subject_faculty"
    id         = Column(Integer, primary_key=True)
    subject_id = Column(Integer, ForeignKey("subjects.id"))
    faculty_id = Column(Integer, ForeignKey("faculty.id"))

    subject = relationship("Subject", back_populates="faculty_links")
    faculty = relationship("Faculty", back_populates="subject_links")


class BusRoute(Base):
    __tablename__ = "bus_routes"
    id             = Column(Integer, primary_key=True)
    route_number   = Column(String(10), unique=True, nullable=False)
    route_name     = Column(String(150), nullable=False)
    departure_time = Column(Time, nullable=False)
    return_time    = Column(Time)
    driver_name    = Column(String(100))
    driver_phone   = Column(String(15))

    stops = relationship("BusStop", back_populates="route", order_by="BusStop.stop_order")


class BusStop(Base):
    __tablename__ = "bus_stops"
    id           = Column(Integer, primary_key=True)
    route_id     = Column(Integer, ForeignKey("bus_routes.id"))
    stop_name    = Column(String(100), nullable=False)
    stop_order   = Column(Integer, nullable=False)
    arrival_time = Column(Time, nullable=False)

    route = relationship("BusRoute", back_populates="stops")


class SeatingAllocation(Base):
    __tablename__ = "seating_allocation"
    __table_args__ = (UniqueConstraint("exam_id", "student_id"),)
    id          = Column(Integer, primary_key=True)
    exam_id     = Column(Integer, ForeignKey("exams.id"))
    student_id  = Column(Integer, ForeignKey("students.id"))
    hall        = Column(String(50), nullable=False)
    seat_number = Column(String(10), nullable=False)

    exam    = relationship("Exam", back_populates="seating")
    student = relationship("Student", back_populates="seating_allocations")


class CollegeEvent(Base):
    __tablename__ = "college_events"
    id                = Column(Integer, primary_key=True)
    title             = Column(String(200), nullable=False)
    description       = Column(Text)
    event_date        = Column(Date, nullable=False)
    event_time        = Column(Time)
    venue             = Column(String(100))
    organizer         = Column(String(100))
    registration_link = Column(String(255))
    created_at        = Column(DateTime(timezone=True), server_default=func.now())


class Notification(Base):
    __tablename__ = "notifications"
    id                   = Column(Integer, primary_key=True)
    title                = Column(String(200), nullable=False)
    body                 = Column(Text, nullable=False)
    target_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    sent_at              = Column(DateTime(timezone=True), server_default=func.now())
    sent_by              = Column(String(100))

class SmartDocReview(Base):
    __tablename__ = "smart_doc_reviews"

    id = Column(Integer, primary_key=True, index=True)

    document_id = Column(
        String,
        unique=True,
        nullable=False,
        index=True,
    )

    filename = Column(String, nullable=False)

    document_type = Column(String, nullable=False)

    extracted_data = Column(JSON, nullable=False)

    status = Column(
        String,
        default="pending",
        nullable=False,
    )

    reviewed_by = Column(String, nullable=True)

    reviewed_at = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )
