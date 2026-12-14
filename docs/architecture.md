# Architecture

DVI splits the work into a deterministic local part and a reasoning part. The local part is cheap to rerun and easy to test. The reasoning part is replaceable: a chat agent, a CLI model or your own adapter.

## Stages

| # | Stage | Runs | Main output |
|---|---|---|---|
| 1 | Probe and extract audio | Local, FFmpeg | `metadata.json`, `original16k.wav` (removed after a valid run) |
| 2 | Speech to text | Cohere Transcribe 2 on CPU | `asr_original.json`, `transcript.jsonl` |
| 3 | Caption merge | Local, optional | `post_context.json` |
| 4 | Visual Survey | Local, OpenCV and FFmpeg | `survey.jpg`, `agent_request.json` |
| 5 | Agent review | You, in chat or through an adapter | `agent_rounds/`, `narrative.jsonl` |
| 6 | Product deep dive | Local plus agent, V6 only | `product_request.json`, `products/` |
| 7 | Package output | Local | `master_video.json`, `llm_brief.json`, `QA.jsonl` |

Stages 1 to 4 never call a hosted model. Stage 5 never edits the ASR result. If a claim needs different words, the agent records the difference in its own output and keeps the original.

## Custom JSON output

After the review, use [the single-video guide](../examples/video_review/README.md) to produce project_result.json. The validator checks configured keys inside answers, types of found values and evidence references.

## Why the order matters

Older versions cut scenes first, then transcribed, then sampled frames. That produced thousands of near-duplicate images before anyone knew which second mattered.

The current order reads speech first. The agent names the seconds that need eyes. The sampler then takes one, two or four frames per second only inside those windows. The result is fewer images, smaller storage and a clear reason for each image.

## Evidence model

Every claim points to an ID from one of these sources:

- `transcript_*`: a speech segment with start and end seconds.
- `survey_*`: one cell in the overview board, with a known time.
- `ocr_frame_*`: a full-resolution crop taken at a requested second.
- `moments_*`: a detected visual change inside a reviewed window.
- `caption`: the post caption, when present.

A claim without a reference is rejected by the validator. A visual claim must point to a visual source. A caption claim cannot be used as proof of speech.

## Folder map

```text
reverse_video/
  __main__.py          single-video entrypoint and flags
  batch.py             folder runner, resume and state
  batch_asr.py         one Cohere load for the whole batch
  asr.py               speech-to-text adapter
  media.py             probe, audio and frame extraction
  transcript_flow.py   transcript review request and reply
  survey.py            overview board and sampling
  agent_review.py      review rounds and narrative
  product_*.py         V6 product windows and boards
  mentions.py          brand mention contract
  project_batch.py     project schema, prompt and results
  qa.py                compact Q&A views
  monitor.py           terminal progress table
tests/                 unit tests, no network
prompts/               agent instructions and reply examples
contracts/             JSON schemas
examples/              a project setup you can copy
```

Each module owns one job. `media.py` does not know about brands. `brands.py` does not decode video. `qa.py` does not run models.

## State and resume

Each stage writes a checkpoint with a source hash. A rerun checks the hash before reuse. If the video, caption or request changed, the stale result is ignored.

A batch stops on error, not on a partly written file. Rerun the same command with the same `--out` folder. Valid transcripts are reused. An unfinished video restarts from its unfinished stage.

`batch_status.json` is the source of truth for progress. `run_status.json` is the source of truth for one video.

## Contracts

Three JSON schemas define the boundary between code and agent:

- `contracts/chat_review.schema.json`: review round and narrative.
- `contracts/core.schema.json`: shared video fields.
- `contracts/project.schema.json`: extra fields for one project.

The code checks structure, IDs, source hash and evidence references. It cannot check whether a conclusion is fair. That remains the reviewer's job.
