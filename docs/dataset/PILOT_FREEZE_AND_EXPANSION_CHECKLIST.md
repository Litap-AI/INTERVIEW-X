# Pilot Freeze and Answer Expansion Checklist

## Freeze the validated pilot

- [ ] Run full Ruff and pytest checks.
- [ ] Confirm the consolidated 40-record validation passed.
- [ ] Confirm the final split integrity audit passed.
- [ ] Run `scripts/freeze_pilot_snapshot.py`.
- [ ] Preserve the generated freeze archive and `FREEZE_MANIFEST.json`.
- [ ] Do not edit the frozen snapshot.

## Prepare the expansion

- [ ] Add 40 inadequate variants.
- [ ] Add 40 weak variants.
- [ ] Add 40 exceptional variants.
- [ ] Preserve original question IDs and source answers.
- [ ] Assign unique deterministic answer IDs to new variants.
- [ ] Record actual AI provenance and prompt-template version.
- [ ] Keep intended design profile in a sidecar file, never in the rubric evaluation label.
- [ ] Validate all new records and evidence spans.
- [ ] Generate model evaluations as separate unreviewed silver labels.
- [ ] Regenerate question-grouped splits after the expanded dataset is frozen.
- [ ] Run cross-partition, source-hash, and foreign-key audits.
