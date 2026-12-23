-- Split the algorithm's advantage into two parts.
-- better_videos_only: take the videos the algorithm picked, as often as it picked
-- them, but use how each one did when it was shown to random people.
-- The rest of the advantage comes from who and when the algorithm showed them to.
WITH fair_score AS (
    SELECT video_id, AVG(long_view) AS fair_rate
    FROM views
    WHERE feed = 'random'
    GROUP BY video_id
)
SELECT (SELECT AVG(long_view) FROM views WHERE feed = 'random') AS random_feed,
       AVG(fair_rate) AS better_videos_only,
       AVG(long_view) AS algorithm_feed
FROM views
JOIN fair_score ON fair_score.video_id = views.video_id
WHERE feed = 'algorithm';
