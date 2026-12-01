-- ============================================================================
-- AWS IoT Core SQL Topic Rules (SQL Version: 2016-03-23)
-- Note: Provision via IaC (Terraform / AWS CDK / CLI) injecting S3 bucket names
-- and SNS Topic ARNs from environment variables—never hardcode account IDs.
-- ============================================================================

-- Rule 1: Route all raw critical power & cooling telemetry envelopes to Amazon S3
-- Target Action (Placeholder): S3 PutObject -> s3://${TELEMETRY_BUCKET}/raw/site=${site_id}/asset=${asset_id}/${timestamp()}.json
SELECT
    asset_id,
    site_id,
    timestamp,
    cycle_index,
    fault_mode,
    epms,
    bms,
    cooling,
    topic() AS mqtt_topic,
    timestamp() AS ingested_epoch_ms
FROM 'dc/+/critical-power/+/telemetry'

-- ============================================================================

-- Rule 2: Deterministic High-Severity Edge Alert Routing to Amazon SNS
-- Target Action (Placeholder): SNS Publish -> ${CRITICAL_ALERTS_SNS_ARN}
-- TODO: Calibrate threshold limits against OEM 500 kVA UPS thermal derating curves
--       and ISO 10816-3 Class II pump vibration alarm boundaries.
SELECT
    asset_id,
    site_id,
    timestamp,
    fault_mode,
    bms.igbt_temp_c AS igbt_temp_c,
    epms.thd_current_pct AS thd_current_pct,
    cooling.pump_vibration_rms_mms AS pump_vibration_rms_mms,
    cooling.coolant_dp_bar AS coolant_dp_bar
FROM 'dc/+/critical-power/+/telemetry'
WHERE
    bms.igbt_temp_c >= 85.0
    OR epms.thd_current_pct >= 8.0
    OR cooling.pump_vibration_rms_mms >= 4.5
    OR cooling.coolant_dp_bar <= 0.9
