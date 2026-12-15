ALTER TABLE training_run
    ADD COLUMN checkpoints jsonb NOT NULL DEFAULT '{}',
    ADD COLUMN progress jsonb,
    ADD COLUMN retries integer NOT NULL DEFAULT 0,
    ADD COLUMN forecast_id uuid REFERENCES forecast_run(id);

ALTER TABLE model_version
    ADD COLUMN active boolean NOT NULL DEFAULT false,
    ADD COLUMN experimental boolean NOT NULL DEFAULT false,
    ADD COLUMN automl jsonb;

CREATE UNIQUE INDEX one_active_model
    ON model_version(dataset_id, scope, target, entity_id) NULLS NOT DISTINCT WHERE active;

CREATE TABLE automl_profile (
    dataset_id uuid PRIMARY KEY REFERENCES dataset(id),
    summary jsonb NOT NULL
);

-- Keep the December boundary on all legacy requests.
ALTER TABLE forecast_run
    ADD COLUMN rolling boolean NOT NULL DEFAULT false,
    DROP CONSTRAINT forecast_run_check,
    ADD CONSTRAINT forecast_start_policy CHECK (
        extract(day FROM fiscal_start) = 1 AND fiscal_start > fit_end
        AND CASE WHEN rolling THEN fiscal_start = fit_end + interval '1 month'
                 ELSE extract(month FROM fiscal_start) = 12 END
    );
