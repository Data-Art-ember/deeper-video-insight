<h1 align="center">DVI · Deeper Video Insight</h1>

<p align="center"><strong>Analyse video with local models and your AI assistant.</strong></p>

<p align="center">
  <a href="https://data-art-ember.github.io/deeper-video-insight/">Website</a> ·
  <a href="https://data-art-ember.github.io/deeper-video-insight/#film">Watch the 67-second film</a> ·
  <a href="docs/architecture.md">Architecture</a> ·
  <a href="docs/pipeline-v5.md">V5 guide</a> ·
  <a href="docs/pipeline-v6.md">V6 guide</a>
</p>

<p align="center">
  <img alt="Python 3.11" src="https://img.shields.io/badge/Python-3.11-2b3137?style=flat-square&logo=python&logoColor=white">
  <img alt="Runs local by default" src="https://img.shields.io/badge/local-by%20default-1f6feb?style=flat-square">
  <img alt="Tested on Apple Silicon" src="https://img.shields.io/badge/tested-Apple%20Silicon-555?style=flat-square">
  <img alt="MIT licence" src="https://img.shields.io/badge/licence-MIT-2ea44f?style=flat-square">
</p>

---

DVI turns a video into a time-coded transcript and a set of frames you can inspect. Ask Claude Code, Codex, Gemini or DeepSeek to review the material, explain a sequence and cite the exact moment behind each answer. You choose what to share. A hosted assistant may send data to its provider.

**What if nobody speaks?** Watch the AI-generated skincare example. A creator writes “No sticky finish” on screen. The bottle says “MIVORA / DEW MILK / 50 mL.” A reviewer can use the V5 survey to read the overlay at 6.27 seconds, then inspect a V6 crop at 8.00 seconds to verify the packaging. Keep the creator’s opinion separate from the printed label. Frames are sampled, so brief text can be missed.

[Try the nine-second music-only clip](https://github.com/Data-Art-ember/deeper-video-insight/releases/download/v0.2.2/review.mp4) · [See the V5 survey](https://github.com/Data-Art-ember/deeper-video-insight/releases/download/v0.2.2/survey.jpg) · [See the V6 detail](https://github.com/Data-Art-ember/deeper-video-insight/releases/download/v0.2.2/label.jpg)

## Choose a mode

| Mode | Use it for | Output |
|---|---|---|
| **V5 · Basic** | Understand the story, speech and key frames | Local transcript, image sheet and master_video.json, then a reviewed narrative |
| **V6 · Advanced** | Define output fields and review fine detail, including optional product close-ups | After review and validation, one project_result.json per video with your fields under answers |

[Start locally](#quickstart) · [Work with Claude Code or Codex](docs/assistants.md) · [Configure JSON](examples/video_review/README.md)

## Benchmark · six videos

Each row covers the **same six Vietnamese clips** (333.7 seconds total, four narrated and two music-led). DVI ran locally on a 16 GB M2 MacBook Air. Standalone assistants answered content questions. The DVI rows end **before AI review**, so the times measure different work.

| Run | Videos | Total | Per video | Uncached tokens¹ | Observation |
|---|---:|---:|---:|---:|---|
| **DVI V5 · fresh** | 6 | 148.09 s | 24.68 s | 0 hosted | ✓ Local transcripts and frame sheets for all six |
| **DVI V5 · resume** | 6 | 0.46 s | 0.08 s | 0 hosted | ✓ Reused saved work on unchanged inputs |
| Gemini 4 Hydrogen Low · standalone | 6 | 158 s | 26.3 s | — | Fastest measured standalone run |
| Gemini 4 Neon Low · standalone | 6 | 249 s | 41.5 s | — | Main topic identified on all six |
| Gemini 4 Carbon Low · standalone | 6 | 278 s | 46.3 s | — | Main topic identified on all six |
| GPT-6.3 Astra Low · standalone | 6 | — | — | 192,505 | Found a two-frame title. Audio needed one retry. |

¹ Input minus cached input plus output. Astra used 156,209 tokens for the six successful attempts alone. Dashes mean unavailable. Local preparation uses CPU and memory. AI review can add time and tokens. We have no matched end-to-end cost or quality result for DVI with Claude Code or Codex.

**Measured DVI gains in separate tests** — ✓ 36.9% less time across 10 clips with one model load (365 → 230.5 s), with identical transcripts and timestamps. ✓ 67.6% less storage for five clips after verified WAV cleanup (10.77 → 3.49 MiB).

[Run Hydrogen, Neon, Carbon or standalone Astra](docs/assistants.md#standalone-comparison-without-dvi) · [Method and limitations](docs/benchmark.md)

## What makes DVI different

**Evidence over fluency.** A claim without a reference is rejected. Speech claims point to transcript segments. Visual claims point to a named frame. Caption claims cannot prove speech.

**Speech first, not frame first.** Earlier versions cut scenes and sampled thousands of images before anyone knew which second mattered. DVI reads the transcript, then asks for eyes only where a claim needs proof.

**The original stays original.** ASR output is never rewritten. If the reviewer disagrees, the correction goes in the review layer, next to the untouched source.

**Model-agnostic.** The local stages do not call an LLM. Connect a chat agent, a CLI model or your own adapter. Swap the model without changing the data contract.

**Built for folders, not demos.** One model load per batch, checkpoint per stage, resume after a stop, a live terminal monitor and Q&A over saved results.

## Illustrative review excerpt

```json
{
  "decision": "sufficient",
  "summary": "The tutorial shows how to fold a paper crane.",
  "beats": [
    {
      "start": 0,
      "end": 8,
      "role": "hook",
      "text": "The presenter introduces a square sheet of paper.",
      "refs": ["survey_0", "transcript_000003"]
    },
    {
      "start": 8,
      "end": 31,
      "role": "proof",
      "text": "The slide shows the first diagonal fold.",
      "refs": ["survey_5"]
    }
  ],
  "limitations": "The final fold is outside this excerpt."
}
```

The example is shortened. The validator also checks the request ID, the source hash, the time ranges and every reference.

## The pipeline

<p align="center">
  <img src="assets/pipeline.svg" alt="DVI pipeline: audio, speech, survey, review, narrative" width="100%">
</p>

| Stage | What happens | Who runs it |
|---|---|---|
| 1. Audio | FFmpeg extracts mono 16 kHz audio and probes the clip. | Local |
| 2. Speech | Cohere Transcribe 2 returns words with timestamps. | Local, CPU |
| 3. Context | Caption from the post is merged when a QC file exists. | Local |
| 4. Survey | Up to 24 frames, chosen by time and visual change. | Local |
| 5. Review | The agent reads, asks for more frames, then concludes. | You or your adapter |
| 6. Narrative | Beats with a role, a time range and evidence refs. | Local validation |
| 7. Package | `QA.jsonl`, `llm_brief.json`, `master_video.json`. | Local |

A review can ask for 1, 2 or 4 frames per second inside a named window. That is how a 76-second clip can be reviewed with four images instead of 2,280.

## V6 and custom JSON

Use [the single-video guide](examples/video_review/README.md) to select keys in schema.json and describe them in prompt.md. After the AI returns a reply, reverse_video.project_contract checks the keys, values and evidence IDs and writes project_result.json. You can reuse this step after V5. The --deep-products flag adds a targeted visual pass only.

Example excerpt from a validated result:

```json
{"answers":{"topic":{"status":"found","value":"How to fold a paper crane","evidence_refs":[{"video_id":"sample","core_revision":"r1","evidence_id":"transcript_000003"}]}}}
```

[Advanced visual review](docs/pipeline-v6.md)

## Local measurements

On a MacBook Air M2, 16 GB RAM, CPU only:

| Metric | Result |
|---|---:|
| Average per video | 32.2 s |
| Peak RAM | 10.7 GB |
| 5 mixed 720p clips | 31.2 MiB |
| Batch speech load, 10 clips | 365 s → 230 s (-36.9%) |

These are baseline numbers from one machine and a small sample. There is no independent gold answer set yet. Read [docs/benchmark.md](docs/benchmark.md) before you quote them.

## Quickstart

Requirements: Python 3.11, `uv`, FFmpeg with `ffprobe`, Git, about 10 GB free. Tested on macOS Apple Silicon. Linux and WSL2 are untested.

```sh
git clone https://github.com/Data-Art-ember/deeper-video-insight.git
cd deeper-video-insight
sh portable/setup.sh
.venv/bin/python download_models.py
.venv/bin/python download_models.py --check-only
```

Analyse one clip:

```sh
./run_video.command '/path/to/video.mp4' --out runs/clip
```

Check the transcript and survey in the output folder. [Ask an AI assistant to review the evidence](docs/assistants.md), then import its JSON reply.

```sh
./run_video.command '/path/to/video.mp4' --out runs/clip --agent-response runs/reply.json
```

Run a folder and watch it:

```sh
.venv/bin/python -m reverse_video.batch input --out runs/my_batch
.venv/bin/python -m reverse_video.monitor runs/my_batch
```

Ask over saved results, without reprocessing:

```sh
.venv/bin/python -m reverse_video.qa runs/my_batch
```

## Outputs

Each video keeps its own folder:

- `TRANSCRIPT.md`: readable speech with time codes.
- `asr_original.json`: untouched ASR result.
- `master_video.json`: full record.
- `llm_brief.json`: compact view for a model.
- `narrative.jsonl`: beats with evidence references.
- `QA.md`, `QA.jsonl`, `qa.json`: saved answers.
- `timings.json`, `run_status.json`: cost and state.

`vision/text: not_requested` means a frame was not read. It does not mean the video has no text.

## Honest limits

- One frame per second can miss text shown for less than one second.
- Dense shelves can dominate a sample board. V5 reports what it can prove, not everything on screen.
- ASR mishears Vietnamese brand names. The reviewer must check caption and on-screen text.
- There is no automatic model call. You must supply a reviewer or an adapter.
- The tested platform is macOS on Apple Silicon. Treat other platforms as unverified.

## Models and licences

- **Cohere Transcribe 2.0**, Apache-2.0. Pinned revision and checksum in `download_models.py`.
- **BS-RoFormer**, optional voice separation, off by default.
- **FFmpeg**, LGPL or GPL depending on the build.

This repository ships no weights and no source videos. Check [docs/models.md](docs/models.md) before deployment.

## Sharing the review

Keep source files, transcripts, paths and screenshots private unless you have permission to share them. See [Security](SECURITY.md).


## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). Run the tests before a pull request:

```sh
.venv/bin/python -B -m unittest discover -s tests
```

## Licence

MIT. See [LICENSE](LICENSE).
