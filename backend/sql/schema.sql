-- ============================================================
-- MITRA - Smart Campus Chatbot - PostgreSQL Schema
-- Run: psql -U postgres -d mitradb -f schema.sql
-- ============================================================

CREATE TABLE IF NOT EXISTS departments (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    code VARCHAR(10) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS students (
    id SERIAL PRIMARY KEY,
    usn VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    semester INTEGER DEFAULT 1,
    section VARCHAR(5) DEFAULT 'A',
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS subjects (
    id SERIAL PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    code VARCHAR(20) UNIQUE NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    semester INTEGER NOT NULL,
    credits INTEGER DEFAULT 4
);

CREATE TABLE IF NOT EXISTS exams (
    id SERIAL PRIMARY KEY,
    subject_id INTEGER REFERENCES subjects(id),
    exam_type VARCHAR(50) NOT NULL,   -- CIA-1, CIA-2, SEE, Practical
    exam_date DATE NOT NULL,
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    hall VARCHAR(50),
    max_marks INTEGER DEFAULT 50,
    semester INTEGER NOT NULL,
    department_id INTEGER REFERENCES departments(id),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS timetable (
    id SERIAL PRIMARY KEY,
    subject_id INTEGER REFERENCES subjects(id),
    department_id INTEGER REFERENCES departments(id),
    semester INTEGER NOT NULL,
    section VARCHAR(5) DEFAULT 'A',
    day_of_week VARCHAR(15) NOT NULL,   -- Monday, Tuesday, etc.
    period_number INTEGER NOT NULL,     -- 1 to 7
    start_time TIME NOT NULL,
    end_time TIME NOT NULL,
    room VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS faculty (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(15),
    department_id INTEGER REFERENCES departments(id),
    designation VARCHAR(100),
    cabin VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS subject_faculty (
    id SERIAL PRIMARY KEY,
    subject_id INTEGER REFERENCES subjects(id),
    faculty_id INTEGER REFERENCES faculty(id)
);

CREATE TABLE IF NOT EXISTS bus_routes (
    id SERIAL PRIMARY KEY,
    route_number VARCHAR(10) UNIQUE NOT NULL,
    route_name VARCHAR(150) NOT NULL,
    departure_time TIME NOT NULL,
    return_time TIME,
    driver_name VARCHAR(100),
    driver_phone VARCHAR(15)
);

CREATE TABLE IF NOT EXISTS bus_stops (
    id SERIAL PRIMARY KEY,
    route_id INTEGER REFERENCES bus_routes(id),
    stop_name VARCHAR(100) NOT NULL,
    stop_order INTEGER NOT NULL,
    arrival_time TIME NOT NULL
);

CREATE TABLE IF NOT EXISTS seating_allocation (
    id SERIAL PRIMARY KEY,
    exam_id INTEGER REFERENCES exams(id),
    student_id INTEGER REFERENCES students(id),
    hall VARCHAR(50) NOT NULL,
    seat_number VARCHAR(10) NOT NULL,
    UNIQUE(exam_id, student_id)
);

CREATE TABLE IF NOT EXISTS college_events (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    event_date DATE NOT NULL,
    event_time TIME,
    venue VARCHAR(100),
    organizer VARCHAR(100),
    registration_link VARCHAR(255),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS notifications (
    id SERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    body TEXT NOT NULL,
    target_department_id INTEGER REFERENCES departments(id),  -- NULL = all
    sent_at TIMESTAMP DEFAULT NOW(),
    sent_by VARCHAR(100)
);
