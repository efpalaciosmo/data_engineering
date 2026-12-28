-- h08_session_funnel (hard) · lesson 8
-- Data: data/retail.sql (same tables as the lessons)
-- Task: Split web_events into sessions per user: a new session starts on the user's first event or after
-- a gap of MORE than 30 minutes. Number sessions from 1 per user. For each session: start, end,
-- number of events, and reached_checkout = TRUE if it has a 'checkout' event.
-- Output columns: user_id, session_no, session_start, session_end, events, reached_checkout
-- ORDER BY: user_id, session_no
WITH flagged AS (
  SELECT user_id, event_ts, event_type,
         CASE WHEN lag(event_ts) OVER w IS NULL
                OR event_ts - lag(event_ts) OVER w > INTERVAL 30 MINUTE THEN 1 ELSE 0 END AS is_new
  FROM web_events
  WINDOW w AS (PARTITION BY user_id ORDER BY event_ts)
), numbered AS (
  SELECT *, sum(is_new) OVER (PARTITION BY user_id ORDER BY event_ts ROWS UNBOUNDED PRECEDING) AS session_no
  FROM flagged
)
SELECT user_id, session_no, min(event_ts) AS session_start, max(event_ts) AS session_end,
       count(*) AS events, bool_or(event_type = 'checkout') AS reached_checkout
FROM numbered
GROUP BY user_id, session_no
ORDER BY user_id, session_no;
