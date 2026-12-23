-- One row per person in the normal feed, for planning an experiment.
SELECT views.user_id,
       COUNT(*) AS views,
       SUM(long_view) AS long_views,
       COALESCE(ANY_VALUE(user_before.views_before), 0) AS views_before,
       COALESCE(ANY_VALUE(user_before.long_views_before), 0) AS long_views_before
FROM views
LEFT JOIN user_before ON user_before.user_id = views.user_id
WHERE feed = 'algorithm'
GROUP BY views.user_id
ORDER BY views.user_id;
