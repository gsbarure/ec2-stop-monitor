resource "aws_s3_object" "athena_results_prefix" {
  bucket  = aws_s3_bucket.monitoring.bucket
  key     = "athena-results/"
  content = ""
}

resource "aws_athena_workgroup" "ec2_monitor" {
  name          = "${var.project_name}-${var.environment}"
  description   = "EC2 stop monitoring queries"
  force_destroy = true

  configuration {
    result_configuration {
      output_location = "s3://${aws_s3_bucket.monitoring.bucket}/athena-results/"
    }
    bytes_scanned_cutoff_per_query  = 104857600
    enforce_workgroup_configuration = true
  }
}

resource "aws_glue_catalog_database" "ec2_monitor" {
  name        = replace("${var.project_name}_${var.environment}", "-", "_")
  description = "EC2 stop monitoring events"
}

resource "aws_glue_catalog_table" "ec2_stop_events" {
  name          = "ec2_stop_events"
  database_name = aws_glue_catalog_database.ec2_monitor.name
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    "classification"            = "json"
    "compressionType"           = "none"
    "typeOfData"                = "file"
    "projection.enabled"        = "true"
    "projection.year.type"      = "integer"
    "projection.year.range"     = "2024,2030"
    "projection.month.type"     = "integer"
    "projection.month.range"    = "1,12"
    "projection.month.digits"   = "2"
    "projection.day.type"       = "integer"
    "projection.day.range"      = "1,31"
    "projection.day.digits"     = "2"
    "storage.location.template" = "s3://${aws_s3_bucket.monitoring.bucket}/events/$${year}/$${month}/$${day}"
  }

  partition_keys {
    name = "year"
    type = "int"
  }
  partition_keys {
    name = "month"
    type = "int"
  }
  partition_keys {
    name = "day"
    type = "int"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.monitoring.bucket}/events/"
    input_format  = "org.apache.hadoop.mapred.TextInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat"

    ser_de_info {
      name                  = "JsonSerDe"
      serialization_library = "org.apache.hive.hcatalog.data.JsonSerDe"
      parameters = {
        "serialization.format"        = "1"
        "ignore.malformed.json"       = "true"
      }
    }

    columns {
      name = "event_name"
      type = "string"
    }
    columns {
      name = "event_source"
      type = "string"
    }
    columns {
      name = "event_time"
      type = "string"
    }
    columns {
      name = "region"
      type = "string"
    }
    columns {
      name = "username"
      type = "string"
    }
    columns {
      name = "instance_ids"
      type = "array<string>"
    }
    columns {
      name = "processed_at"
      type = "string"
    }
  }
}
