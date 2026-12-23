-- One row per person who saw both feeds. People are the unit for error bars,
-- because views by the same person are not independent.
SELECT user_id,
       COUNT(*) FILTER (WHERE feed = 'algorithm') AS algorithm_views,
       SUM(long_view) FILTER (WHERE feed = 'algorithm') AS algorithm_long,
       COUNT(*) FILTER (WHERE feed = 'random') AS random_views,
       SUM(long_view) FILTER (WHERE feed = 'random') AS random_long
FROM views
GROUP BY user_id
HAVING algorithm_views > 0 AND random_views > 0
ORDER BY user_id;
