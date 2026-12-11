SELECT event_name, event_time, region, username, instance_ids, year, month, day
FROM ec2_stop_monitor_test.ec2_stop_events
WHERE year  = YEAR(CURRENT_DATE)
  AND month = MONTH(CURRENT_DATE)
  AND day  >= DAY(CURRENT_DATE) - 7
ORDER BY event_time DESC
LIMIT 100;
