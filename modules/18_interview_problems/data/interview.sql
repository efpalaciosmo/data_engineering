-- Classic interview schemas. Small on purpose, with the edge cases interviewers like:
-- salary ties, a department without employees, duplicates, gaps, banned users.
CREATE TABLE departments (dept_id INTEGER, dept_name VARCHAR);
INSERT INTO departments VALUES (1, 'Engineering'), (2, 'Sales'), (3, 'Finance'), (4, 'Legal');

CREATE TABLE employees (emp_id INTEGER, emp_name VARCHAR, dept_id INTEGER, salary INTEGER, manager_id INTEGER);
INSERT INTO employees VALUES
  (1, 'Rosa', 1, 180, NULL), (2, 'Diego', 1, 150, 1), (3, 'Elena', 1, 150, 1), (4, 'Felipe', 1, 120, 2),
  (5, 'Gina', 1, 110, 2), (6, 'Hugo', 2, 90, 1), (7, 'Irene', 2, 130, 6), (8, 'Julian', 2, 80, 6),
  (9, 'Karen', 3, 100, 1), (10, 'Leo', 3, 100, 9);

-- One row per login; a user can log in several times a day.
CREATE TABLE logins (user_id INTEGER, login_date DATE);
INSERT INTO logins VALUES
  (1, '2024-03-01'), (1, '2024-03-02'), (1, '2024-03-02'), (1, '2024-03-03'), (1, '2024-03-07'),
  (2, '2024-03-01'), (2, '2024-03-03'), (2, '2024-03-04'), (2, '2024-04-02'),
  (3, '2024-03-02'), (3, '2024-03-03'), (3, '2024-03-04'), (3, '2024-03-05'), (3, '2024-04-01'),
  (4, '2024-03-05'), (4, '2024-04-05'), (4, '2024-04-06'),
  (5, '2024-04-03'), (5, '2024-04-04');

-- Ride hailing: a client and a driver per trip; banned users must not count.
CREATE TABLE users (user_id INTEGER, role VARCHAR, banned BOOLEAN);
INSERT INTO users VALUES
  (1, 'client', false), (2, 'client', true), (3, 'client', false), (4, 'client', false),
  (10, 'driver', false), (11, 'driver', false), (12, 'driver', true), (13, 'driver', false);
CREATE TABLE trips (trip_id INTEGER, client_id INTEGER, driver_id INTEGER, status VARCHAR, request_date DATE);
INSERT INTO trips VALUES
  (1, 1, 10, 'completed', '2024-03-01'), (2, 2, 11, 'cancelled_by_driver', '2024-03-01'),
  (3, 3, 12, 'completed', '2024-03-01'), (4, 4, 13, 'cancelled_by_client', '2024-03-01'),
  (5, 1, 10, 'completed', '2024-03-02'), (6, 2, 11, 'completed', '2024-03-02'),
  (7, 3, 13, 'completed', '2024-03-02'), (8, 4, 11, 'completed', '2024-03-02'),
  (9, 1, 11, 'cancelled_by_driver', '2024-03-03'), (10, 3, 10, 'completed', '2024-03-03'),
  (11, 4, 13, 'cancelled_by_client', '2024-03-03');

-- Friendships are stored once per pair.
CREATE TABLE friendships (user_a INTEGER, user_b INTEGER);
INSERT INTO friendships VALUES (1, 2), (1, 3), (1, 4), (2, 3), (2, 4), (3, 5), (4, 5);

-- Account movements: positive deposits, negative withdrawals. txn 6 arrived twice.
CREATE TABLE transactions (txn_id INTEGER, account_id INTEGER, txn_ts TIMESTAMP, amount INTEGER);
INSERT INTO transactions VALUES
  (1, 100, '2024-03-01 09:00', 500), (2, 100, '2024-03-02 10:00', -200), (3, 100, '2024-03-04 11:00', -400),
  (4, 100, '2024-03-05 12:00', 300), (5, 200, '2024-03-01 09:30', 100), (6, 200, '2024-03-03 08:00', 50),
  (6, 200, '2024-03-03 08:00', 50), (7, 200, '2024-03-09 18:00', -20), (9, 200, '2024-03-10 18:00', -10),
  (10, 300, '2024-03-02 07:00', -50), (11, 300, '2024-03-02 07:20', 80), (12, 300, '2024-03-02 09:00', 40);
