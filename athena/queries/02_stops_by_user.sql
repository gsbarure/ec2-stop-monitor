SELECT username, COUNT(*) AS stop_events, MIN(event_time) AS first_stop, MAX(event_time) AS last_stop
FROM ec2_stop_monitor_test.ec2_stop_events
WHERE year = YEAR(CURRENT_DATE) AND month = MONTH(CURRENT_DATE)
GROUP BY username
ORDER BY stop_events DESC;
