# liveu-ingest-delivery

Dockerized Python service that monitors LiveU Ingest output folders, remuxes `qualityLevel1.ts` with `ffmpeg -map 0 -c copy`, renames output from `metadata.xml`, optionally copies XML, and uploads artifacts to FTP with temporary upload names and atomic remote rename.

## Overview

Input recording folders are expected under:

`/storage/liveu/ingest/output/<recording_id>/`

A recording is processed only when `done.txt` exists in that folder.

Required per recording:
- `qualityLevel1.ts`
- `metadata.xml`
- `done.txt`

## Folder Mounts

- `/storage/liveu/ingest/output`: LiveU ingest output root (mounted read-only by default)
- `/config`: persistent config, SQLite state, logs
- `/work`: remux output and temporary files

## Configuration

On first run, if `/config/config.yaml` is missing, the service launches an interactive wizard.

Re-run wizard anytime:

```bash
python -m liveu_ingest_delivery configure
```

All options are documented in [`config.example.yaml`](/Users/alonrliveu.tv/Dev/liveu-ingest-delivery/config.example.yaml).

Notable options:
- `stream_type_filter`: `live`, `storeandforward`, `both`
- `unknown_type_behavior`: `skip` or `fail`
- `ftp_password`: can be `${ENV_VAR}`

## Stream Type Filtering

`metadata.xml` is parsed with IPTC namespace `http://iptc.org/std/nar/2006-10-01/`.

Stream type comes from:

`contentMeta/description[@role="luRole:type"]`

Behavior:
- filter mismatch => `skipped_type_filter`
- missing/unknown type => `skipped_type_unknown` (or `failed` if configured)

## Docker Compose

```bash
docker compose up --build
```

Default compose mounts:
- `/storage/liveu/ingest/output:/storage/liveu/ingest/output:ro`
- `./config:/config`
- `./work:/work`

## CLI Commands

- `run`: start watcher service
- `scan-once`: process completed and unprocessed folders once
- `configure`: run config wizard
- `list-jobs`: print recent statuses from SQLite
- `retry-failed`: reset failed jobs to discovered

## FTP Test

1. Set `ftp_host`, credentials, and remote dir in config.
2. Run `scan-once` with a completed sample recording folder.
3. Verify remote file arrives as final name and is not left with `.uploading` suffix.

## Limitations

- Service only processes `qualityLevel1.ts`.
- No delete/archive behavior for ingest source files.
- Container compatibility is determined by ffmpeg mux support; unsupported stream/container combinations fail with logged ffmpeg output.
