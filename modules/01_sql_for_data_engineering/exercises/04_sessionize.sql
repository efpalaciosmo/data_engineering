-- Exercise 4: sessionization
-- Table: events(user_id INT, event_ts TIMESTAMP)
-- A new session starts at a user's first event, or when the gap since the user's previous event
-- is STRICTLY greater than 30 minutes (a gap of exactly 30 minutes stays in the same session).
-- Output columns: user_id, session_id (1, 2, 3... per user, in time order), session_start,
--                 session_end, n_events
-- ORDER BY user_id, session_id
-- Your answer below. Replace the placeholder query.
SELECT NULL AS todo WHERE FALSE;
