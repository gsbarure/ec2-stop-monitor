SELECT event_name, event_time, username, instance_ids, region
FROM ec2_stop_monitor_test.ec2_stop_events
WHERE year  = YEAR(CURRENT_DATE)
  AND month = MONTH(CURRENT_DATE)
  AND day   = DAY(CURRENT_DATE)
  AND from_iso8601_timestamp(event_time) >= (CURRENT_TIMESTAMP - INTERVAL '1' HOUR)
ORDER BY event_time DESC;
