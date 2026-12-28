# City pack schemas and validation rules

A city pack is a directory containing two UTF-8 JSON files:

- `locations.json` — an array of location objects ([`location.schema.json`](location.schema.json)).
- `echoes.json` — an array of echo objects ([`echo.schema.json`](echo.schema.json)).

Validate a pack with the canonical validator (no extra dependencies):

```text
py tools/validate_content.py content/city-packs/pilot-city
py tools/validate_content.py examples/custom-pack
```

`validate_pack` in `src/echoes_core/content.py` is the source of truth used by the validator CLI, the Python CLI, and the web server. In addition to the per-object JSON Schema fields, it enforces pack-level rules that single-file schemas cannot express:

- Both arrays exist and are non-empty.
- Location `id`s and echo `id`s are unique across the pack; choice `id`s are unique within their echo.
- Every echo's `location_id` references a location defined in `locations.json`.
- Each echo has **exactly three choices, one per tone**: `comfort`, `confront`, and `silence` (the browser client submits responses by tone, so duplicate tones create ambiguous buttons). `day_index` and `act` are integers `>= 1` (booleans and fractional floats are rejected).
- Coordinates are finite numbers (`lat` in `[-90, 90]`, `lng` in `[-180, 180]`), `radius_m` (default `40` when omitted) is finite and `> 0`, and narrative strings (`name`, `district`, `title`, `preview`, `full_memory`, `standard_memory`, choice `text`) are non-empty.
- **`day_index` values are contiguous starting at `1`** (e.g. `1, 2, 3`, never `1, 2, 4` or `2, 3`). New saves start at `current_day_index = 1`, and completing an echo sets `current_day_index = max(current_day_index, day_index + 1)`. An echo is `available` only when its `day_index` equals `current_day_index` (or is older), so starting above day 1 or leaving a gap strands later echoes in `locked_time`.

Multiple echoes may share the same location on different days, and packs may define more locations than are referenced by current echoes. Packs with more than 15 echoes are valid content (`free_echo_limit` is a `ProgressService` setting, not a pack limit).
