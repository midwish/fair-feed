-- Score every video two ways: from the algorithm's log and from random views.
-- People are split into two halves, so videos can be chosen with one half and
-- judged with the other half.
WITH scores AS (
    SELECT video_id,
           COUNT(*) FILTER (WHERE feed = 'algorithm') AS algorithm_views,
           AVG(long_view) FILTER (WHERE feed = 'algorithm') AS algorithm_rate,
           COUNT(*) FILTER (WHERE feed = 'random') AS random_views,
           AVG(long_view) FILTER (WHERE feed = 'random') AS random_rate,
           AVG(long_view) FILTER (WHERE feed = 'random' AND user_id % 2 = 0) AS random_rate_half_a,
           AVG(long_view) FILTER (WHERE feed = 'random' AND user_id % 2 = 1) AS random_rate_half_b
    FROM views
    GROUP BY video_id
)
SELECT *
FROM scores
WHERE algorithm_views >= $min_views AND random_views >= 100
ORDER BY video_id;
