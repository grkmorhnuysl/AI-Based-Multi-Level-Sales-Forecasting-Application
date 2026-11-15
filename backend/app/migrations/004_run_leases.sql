ALTER TABLE training_run
    ADD COLUMN attempt_id uuid,
    ADD COLUMN worker_id uuid,
    ADD COLUMN claimed_at timestamptz,
    ADD COLUMN heartbeat_at timestamptz,
    ADD COLUMN lease_expires_at timestamptz,
    ADD COLUMN error_code text,
    ADD CONSTRAINT training_processing_owner CHECK (
        status <> 'Processing' OR (
            attempt_id IS NOT NULL AND worker_id IS NOT NULL
            AND claimed_at IS NOT NULL AND heartbeat_at IS NOT NULL
            AND lease_expires_at IS NOT NULL
        )
    ) NOT VALID;

ALTER TABLE forecast_run
    ADD COLUMN attempt_id uuid,
    ADD COLUMN worker_id uuid,
    ADD COLUMN claimed_at timestamptz,
    ADD COLUMN heartbeat_at timestamptz,
    ADD COLUMN lease_expires_at timestamptz,
    ADD COLUMN error_code text,
    ADD CONSTRAINT forecast_processing_owner CHECK (
        status <> 'Processing' OR (
            attempt_id IS NOT NULL AND worker_id IS NOT NULL
            AND claimed_at IS NOT NULL AND heartbeat_at IS NOT NULL
            AND lease_expires_at IS NOT NULL
        )
    ) NOT VALID;

CREATE INDEX training_run_pending ON training_run (created_at, id) WHERE status = 'Pending';
CREATE INDEX forecast_run_pending ON forecast_run (created_at, id) WHERE status = 'Pending';
CREATE INDEX training_run_lease ON training_run (lease_expires_at) WHERE status = 'Processing';
CREATE INDEX forecast_run_lease ON forecast_run (lease_expires_at) WHERE status = 'Processing';
