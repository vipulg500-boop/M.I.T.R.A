-- ============================================================
-- MITRA - Seed / Sample Data
-- Run AFTER schema.sql: psql -U postgres -d mitradb -f seed.sql
-- ============================================================

-- Departments
INSERT INTO departments (name, code) VALUES
  ('Computer Science and Engineering', 'CSE'),
  ('Information Science and Engineering', 'ISE'),
  ('Electronics and Communication Engineering', 'ECE'),
  ('Mechanical Engineering', 'ME'),
  ('Civil Engineering', 'CE')
ON CONFLICT DO NOTHING;

-- Subjects (CSE, Semester 4 & 6)
INSERT INTO subjects (name, code, department_id, semester, credits) VALUES
  ('Database Management Systems', 'CS401', 1, 4, 4),
  ('Design and Analysis of Algorithms', 'CS402', 1, 4, 4),
  ('Computer Networks', 'CS403', 1, 4, 4),
  ('Operating Systems', 'CS404', 1, 4, 4),
  ('Microprocessors', 'CS405', 1, 4, 3),
  ('Machine Learning', 'CS601', 1, 6, 4),
  ('Compiler Design', 'CS602', 1, 6, 4),
  ('Software Engineering', 'CS603', 1, 6, 4)
ON CONFLICT DO NOTHING;

-- Sample Student (password is bcrypt of "test123")
INSERT INTO students (usn, name, email, password_hash, department_id, semester, section) VALUES
  ('1BY23CS217', 'Arjun Kumar', 'arjun@bmsit.in',
   '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 1, 4, 'A'),
  ('1BY23CS001', 'Priya Sharma', 'priya@bmsit.in',
   '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 1, 4, 'A')
ON CONFLICT DO NOTHING;

-- Exams
INSERT INTO exams (subject_id, exam_type, exam_date, start_time, end_time, hall, max_marks, semester, department_id) VALUES
  (1, 'CIA-2', '2026-02-28', '09:00', '10:00', 'Hall A', 30, 4, 1),
  (2, 'CIA-2', '2026-03-02', '09:00', '10:00', 'Hall B', 30, 4, 1),
  (3, 'CIA-2', '2026-03-04', '11:00', '12:00', 'Hall C', 30, 4, 1),
  (4, 'CIA-2', '2026-03-06', '09:00', '10:00', 'Hall A', 30, 4, 1),
  (5, 'CIA-2', '2026-03-08', '11:00', '12:00', 'Hall B', 30, 4, 1),
  (1, 'SEE', '2026-05-10', '09:00', '12:00', 'Main Hall', 100, 4, 1),
  (2, 'SEE', '2026-05-13', '09:00', '12:00', 'Main Hall', 100, 4, 1)
ON CONFLICT DO NOTHING;

-- Timetable (CSE Sem 4, Section A)
INSERT INTO timetable (subject_id, department_id, semester, section, day_of_week, period_number, start_time, end_time, room) VALUES
  (1, 1, 4, 'A', 'Monday',    1, '08:30', '09:20', 'CS-101'),
  (2, 1, 4, 'A', 'Monday',    2, '09:20', '10:10', 'CS-101'),
  (3, 1, 4, 'A', 'Monday',    3, '10:20', '11:10', 'CS-102'),
  (4, 1, 4, 'A', 'Tuesday',   1, '08:30', '09:20', 'CS-101'),
  (5, 1, 4, 'A', 'Tuesday',   2, '09:20', '10:10', 'CS-103'),
  (1, 1, 4, 'A', 'Wednesday', 1, '08:30', '09:20', 'CS-101'),
  (2, 1, 4, 'A', 'Wednesday', 2, '09:20', '10:10', 'CS-102'),
  (3, 1, 4, 'A', 'Thursday',  1, '08:30', '09:20', 'CS-103'),
  (4, 1, 4, 'A', 'Thursday',  2, '09:20', '10:10', 'CS-101'),
  (5, 1, 4, 'A', 'Friday',    1, '08:30', '09:20', 'CS-102'),
  (1, 1, 4, 'A', 'Friday',    2, '09:20', '10:10', 'CS-101')
ON CONFLICT DO NOTHING;

-- Faculty
INSERT INTO faculty (name, email, phone, department_id, designation, cabin) VALUES
  ('Dr. Ramesh Babu', 'ramesh.babu@bmsit.in', '9880001234', 1, 'Professor & HOD', 'CS-Office-1'),
  ('Prof. Meena Shetty', 'meena.shetty@bmsit.in', '9880005678', 1, 'Associate Professor', 'CS-Office-2'),
  ('Dr. Suresh Kumar', 'suresh.kumar@bmsit.in', '9880009012', 1, 'Assistant Professor', 'CS-Office-3'),
  ('Prof. Anitha Rao', 'anitha.rao@bmsit.in', '9880003456', 1, 'Assistant Professor', 'CS-Office-4')
ON CONFLICT DO NOTHING;

-- Subject-Faculty mapping
INSERT INTO subject_faculty (subject_id, faculty_id) VALUES
  (1, 2), (2, 3), (3, 1), (4, 4), (5, 2)
ON CONFLICT DO NOTHING;

-- Bus Routes
INSERT INTO bus_routes (route_number, route_name, departure_time, return_time, driver_name, driver_phone) VALUES
  ('R1', 'Marathahalli - BMSIT', '07:00', '17:30', 'Ramu', '9900012345'),
  ('R2', 'Whitefield - BMSIT',   '07:15', '17:30', 'Shankar', '9900067890'),
  ('R3', 'Hebbal - BMSIT',       '07:00', '17:45', 'Venkat', '9900054321'),
  ('R4', 'JP Nagar - BMSIT',     '07:10', '17:30', 'Gopal', '9900011122'),
  ('R5', 'Banashankari - BMSIT', '07:05', '17:30', 'Kumar', '9900033344')
ON CONFLICT DO NOTHING;

-- Bus Stops
INSERT INTO bus_stops (route_id, stop_name, stop_order, arrival_time) VALUES
  (1, 'Marathahalli Bridge',    1, '07:00'),
  (1, 'Brookefield',            2, '07:10'),
  (1, 'Whitefield Road Signal', 3, '07:18'),
  (1, 'BMSIT Main Gate',        4, '07:45'),
  (2, 'Whitefield',             1, '07:15'),
  (2, 'Mahadevapura',           2, '07:25'),
  (2, 'BMSIT Main Gate',        3, '07:50'),
  (3, 'Hebbal Flyover',         1, '07:00'),
  (3, 'Yelahanka',              2, '07:15'),
  (3, 'Jakkur',                 3, '07:30'),
  (3, 'BMSIT Main Gate',        4, '08:00')
ON CONFLICT DO NOTHING;

-- College Events
INSERT INTO college_events (title, description, event_date, event_time, venue, organizer) VALUES
  ('Technova 2026', 'Annual National Level Technical Fest - Hackathon, Paper Presentation, Robotics', '2026-03-15', '09:00', 'College Auditorium', 'CSE Dept'),
  ('Freshers Day 2026', 'Welcome event for first year students', '2026-03-20', '10:00', 'Open Air Theatre', 'Student Council'),
  ('Industry Expert Talk - AI/ML', 'Talk by senior engineer from Google Bangalore', '2026-03-10', '14:00', 'Seminar Hall 1', 'Training & Placement Cell')
ON CONFLICT DO NOTHING;

-- Seating Allocation
INSERT INTO seating_allocation (exam_id, student_id, hall, seat_number) VALUES
  (1, 1, 'Hall A', 'A-15'),
  (1, 2, 'Hall A', 'A-16'),
  (2, 1, 'Hall B', 'B-08'),
  (2, 2, 'Hall B', 'B-09')
ON CONFLICT DO NOTHING;
