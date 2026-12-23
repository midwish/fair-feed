-- How do the two feeds compare on the main metric and the guardrails?
SELECT feed,
       COUNT(*) AS views,
       COUNT(DISTINCT user_id) AS people,
       COUNT(DISTINCT video_id) AS videos,
       AVG(long_view) AS long_view_rate,
       AVG(watch_seconds) AS watch_seconds,
       AVG(is_like) AS like_rate,
       AVG(is_follow) AS follow_rate,
       AVG(is_hate) AS dislike_rate
FROM views
GROUP BY feed
ORDER BY feed;
