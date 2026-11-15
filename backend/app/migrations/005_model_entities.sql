ALTER TABLE training_run ADD COLUMN entity_id text;
ALTER TABLE model_version ADD COLUMN entity_id text;

ALTER TABLE training_run
    ADD CONSTRAINT training_scope_entity CHECK (
        (scope = 'company' AND entity_id IS NULL)
        OR (scope <> 'company' AND entity_id IS NOT NULL AND btrim(entity_id) <> '')
    ),
    ADD CONSTRAINT training_run_entity_key UNIQUE (id, entity_id);

ALTER TABLE model_version
    ADD CONSTRAINT model_scope_entity CHECK (
        (scope = 'company' AND entity_id IS NULL)
        OR (scope <> 'company' AND entity_id IS NOT NULL AND btrim(entity_id) <> '')
    ),
    ADD CONSTRAINT model_training_entity_fk FOREIGN KEY (training_run_id, entity_id)
        REFERENCES training_run (id, entity_id),
    ADD CONSTRAINT model_version_entity_key UNIQUE (id, entity_id);

ALTER TABLE forecast_run
    ADD CONSTRAINT forecast_model_entity_fk FOREIGN KEY (model_id, entity_id)
        REFERENCES model_version (id, entity_id);
