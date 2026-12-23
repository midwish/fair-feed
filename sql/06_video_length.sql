-- Do longer videos do better? Ask both feeds the same question.
-- Only videos over 18 seconds. A long view means 18 seconds of watching for them,
-- but it means the whole video for shorter ones, so mixing them is not fair.
SELECT CASE
           WHEN video_seconds < 30 THEN '1. 18-30 s'
           WHEN video_seconds < 60 THEN '2. 30-60 s'
           WHEN video_seconds < 120 THEN '3. 1-2 min'
           ELSE '4. over 2 min'
       END AS length,
       feed,
       user_id,
       COUNT(*) AS views,
       SUM(long_view) AS long_views
FROM views
WHERE video_seconds > 18
GROUP BY length, feed, user_id
ORDER BY length, feed, user_id;
