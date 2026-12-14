# V5 - default pipeline

V5 is the basic mode. Follow the story, compare speech with on-screen text and cite the relevant seconds.

## Run one clip

```sh
./run_video.command '/path/to/video.mp4' --out runs/my_clip
```

The local part writes:

- `TRANSCRIPT.md`: readable transcript with time codes.
- `transcript_review_request.json`: speech plus caption.
- `survey.jpg`: up to 24 overview samples.
- `agent_request.json`: every sample with its second and ID.

Then read the files and reply:

```sh
./run_video.command '/path/to/video.mp4' --out runs/my_clip --agent-response reply.json
```

Copy `request_id` and `source_sha256` from the latest `agent_request.json`. Set `reviewer`, `summary` and `decision`.

## Decisions

| Decision | Meaning |
|---|---|
| `sufficient` | Evidence is enough. Return beats with start, end, role, text and refs. |
| `needs_visual` | Ask for specific windows. Each window can set `sample_fps` to 1, 2 or 4. |
| `uncertain` | Stop and state what is missing. |
| `moments` | Find abrupt visual changes once in the review chain. |

`needs_visual` can repeat. Each round uses the newest request. Do not reuse an old `request_id`.

## Beats

A narrative beat is one claim with a time range and a role. Example:

```json
{"start": 0, "end": 3, "role": "hook", "text": "Open with a question about low floors", "refs": ["survey_0"]}
```

Roles are fixed so reports stay comparable: `hook`, `context`, `information`, `proof`, `turn`, `payoff`, `cta`, `mood`.

A video with no speech can still end `sufficient` if images prove the content. Explain that in `summary`.

## Batch

```sh
.venv/bin/python -m reverse_video.batch input --out runs/my_batch
.venv/bin/python -m reverse_video.monitor runs/my_batch
```

One Cohere load serves the folder. Videos run one by one to fit 16 GB RAM. The monitor refreshes every two seconds and does not stop the batch when you close it.

## Q&A without reprocessing

```sh
.venv/bin/python -m reverse_video.qa runs/my_batch
```

This rebuilds `QA.md` and `QA.jsonl` from saved data. Use `qa.json`, `words.json` or `asr_original.json` for detail. Do not load a model to answer a question that saved evidence can answer.

## Honest limits

- One frame per second can miss text shown for less than one second.
- The sample board can be dominated by dense shelves and logos.
- ASR can mishear Vietnamese brand names. Check caption and on-screen text.
- A read frame proves a sample, not the whole video.
