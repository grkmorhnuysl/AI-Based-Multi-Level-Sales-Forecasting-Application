ALTER TABLE forecast_run ADD COLUMN completed_at timestamptz;

ALTER TABLE forecast_run ADD CONSTRAINT forecast_completed_at_status
    CHECK (completed_at IS NULL OR (status = 'Completed' AND completed_at >= created_at));
