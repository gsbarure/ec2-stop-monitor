SELECT instance_id, COUNT(*) AS stop_count, MAX(event_time) AS last_stopped_at, username
FROM ec2_stop_monitor_test.ec2_stop_events
CROSS JOIN UNNEST(instance_ids) AS t(instance_id)
WHERE year = YEAR(CURRENT_DATE) AND month = MONTH(CURRENT_DATE)
GROUP BY instance_id, username
ORDER BY stop_count DESC
LIMIT 20;
