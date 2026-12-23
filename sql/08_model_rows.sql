-- One row per view, with only things that were known before the view happened.
-- video_features_statistic is NOT used: it covers the whole month, so it would
-- leak the future into the model.
SELECT views.feed, views.date, views.long_view,
       views.video_seconds,
       views.hourmin // 100 AS hour,
       users.user_active_degree,
       users.register_days,
       users.follow_user_num,
       users.fans_user_num,
       videos.upload_type,
       COALESCE(user_before.views_before, 0) AS user_views_before,
       COALESCE(user_before.long_views_before, 0) AS user_long_before,
       COALESCE(video_before.views_before, 0) AS video_views_before,
       COALESCE(video_before.long_views_before, 0) AS video_long_before
FROM views
JOIN users ON users.user_id = views.user_id
JOIN videos ON videos.video_id = views.video_id
LEFT JOIN user_before ON user_before.user_id = views.user_id
LEFT JOIN video_before ON video_before.video_id = views.video_id
ORDER BY views.time_ms, views.user_id, views.video_id, views.feed;
