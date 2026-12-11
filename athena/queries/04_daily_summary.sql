SELECT year, month, day, COUNT(*) AS total_events, COUNT(DISTINCT username) AS unique_users
FROM ec2_stop_monitor_test.ec2_stop_events
WHERE year = YEAR(CURRENT_DATE) AND month = MONTH(CURRENT_DATE)
GROUP BY year, month, day
ORDER BY day DESC;
