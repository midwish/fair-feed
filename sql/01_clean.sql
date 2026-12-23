-- One clean table with both feeds side by side.
-- Kept: the main feed (tab 1), because almost every random video was shown there.
-- Dropped: ads, videos with no length, and rows that were logged twice.
CREATE OR REPLACE TABLE views AS
WITH both_feeds AS (
    SELECT *, 'algorithm' AS feed FROM log_algorithm
    UNION ALL
    SELECT *, 'random' AS feed FROM log_random
),
numbered AS (
    SELECT both_feeds.*,
           ROW_NUMBER() OVER (PARTITION BY feed, user_id, both_feeds.video_id, time_ms) AS copy_number
    FROM both_feeds
    JOIN videos ON videos.video_id = both_feeds.video_id
    WHERE tab = 1
      AND duration_ms > 0
      AND videos.video_type = 'NORMAL'
)
SELECT feed, user_id, video_id, date, hourmin, time_ms,
       long_view, is_click, is_like, is_follow, is_hate, is_profile_enter,
       duration_ms / 1000.0 AS video_seconds,
       -- Some people replay a video many times. Count at most one full play.
       LEAST(play_time_ms, duration_ms) / 1000.0 AS watch_seconds
FROM numbered
WHERE copy_number = 1;

-- What each person did in the two weeks before. Used to reduce noise later.
CREATE OR REPLACE TABLE user_before AS
SELECT user_id, COUNT(*) AS views_before, SUM(long_view) AS long_views_before
FROM (SELECT DISTINCT ON (user_id, video_id, time_ms) * FROM log_before)
WHERE tab = 1 AND duration_ms > 0
GROUP BY user_id;

-- What each video did in the two weeks before. Used by the model.
CREATE OR REPLACE TABLE video_before AS
SELECT video_id, COUNT(*) AS views_before, SUM(long_view) AS long_views_before
FROM (SELECT DISTINCT ON (user_id, video_id, time_ms) * FROM log_before)
WHERE tab = 1 AND duration_ms > 0
GROUP BY video_id;
