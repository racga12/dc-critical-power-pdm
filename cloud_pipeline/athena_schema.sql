-- ============================================================================
-- Amazon Athena External Table DDL — Historical OT Telemetry Lakehouse
-- Placeholder bucket URI `${TELEMETRY_S3_BUCKET}` must be substituted at deploy time.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS dc_critical_power_pdm;

CREATE EXTERNAL TABLE IF NOT EXISTS dc_critical_power_pdm.ot_telemetry_raw (
    asset_id STRING COMMENT 'Unique critical power/cooling asset identifier (e.g., ups-500kva-01)',
    site_id STRING COMMENT 'Data center facility code',
    `timestamp` STRING COMMENT 'ISO-8601 UTC edge sample timestamp',
    cycle_index BIGINT COMMENT 'Sequential simulator or edge polling cycle index',
    fault_mode STRING COMMENT 'Injected fault label (none in production)',
    epms STRUCT<
        voltage: DOUBLE,
        load_pct: DOUBLE,
        thd_current_pct: DOUBLE
    > COMMENT 'Electrical Power Monitoring System metrics',
    bms STRUCT<
        ambient_temp_c: DOUBLE,
        igbt_temp_c: DOUBLE,
        battery_bank_temp_c: DOUBLE
    > COMMENT 'Thermal and battery bank metrics',
    cooling STRUCT<
        coolant_dp_bar: DOUBLE,
        pump_vibration_rms_mms: DOUBLE
    > COMMENT 'Secondary cooling loop differential pressure and vibration metrics'
)
PARTITIONED BY (
    dt STRING COMMENT 'UTC ingestion date partition (YYYY-MM-DD)'
)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
    'ignore.malformed.json' = 'true'
)
LOCATION 's3://${TELEMETRY_S3_BUCKET}/raw/'
TBLPROPERTIES (
    'classification' = 'json',
    'projection.enabled' = 'false'
    -- TODO: Enable Athena Partition Projection (`dt` date range) or Convert to
    --       Apache Parquet via AWS Glue / CTAS for production query cost control.
);
