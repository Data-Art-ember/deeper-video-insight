# Benchmark

These numbers come from one machine and a small sample. Treat them as a baseline, not a promise.

Machine: MacBook Air M2, 16 GB RAM, macOS, CPU only, Python 3.11.

## Per video

| Metric | Value |
|---|---:|
| Average wall time | 32.2 s |
| Peak RAM | 10.7 GB |
| 5 mixed clips, 720p | 31.2 MiB total |
| Local stages for 5 clips | 107 s |
| Including agent rounds | 2 min 41 s |

Most of the time is speech recognition. In one audit, ASR took 51.2 s for a 46.6 s clip and used 9.4 GB. That is the cost of a local, free model on CPU.

## Batch loading

Loading Cohere once per folder instead of once per video:

| | Per video | One load |
|---|---:|---:|
| 10 clips | 365.0 s | 230.5 s |
| Saving | | 36.9% |
| Peak RAM | 10.85 GiB | 9.53 GiB |

Transcripts matched 10/10 and timestamps differed by at most 0 ms.

## Storage

| Item | Size |
|---|---:|
| 5 clips, audio plus text | 10.77 MiB |
| After verified WAV cleanup | 3.49 MiB (-67.6%) |
| One 80 s clip, video plus audio plus text | 2.81 MiB |
| Same clip with 4 frames | 4.57 MiB |
| Same clip with 12 frames | 6.42 MiB |

Budget about 0.5 MiB per evidence frame. V6 WebP cut image size by 47.8% with the same 8/8 matches on the test set.

## V6 filtering

| Step | Boards | Agent opens |
|---|---:|---:|
| Manual V6 | 655 cells | 34 |
| Integrated V6 | 201 cells | 20 |
| Filter to mentioned brands | 53 cells | 4 |

## What is not measured

- Semantic accuracy. There is no independent gold answer set yet.
- Quota cost of a hosted model. The local pipeline itself does not call one.
- Linux or Windows performance.
- Videos with many speakers, heavy noise or very small text.

Report your own numbers with the machine, the clip count and the command. Do not compare a single clip against a batch average.

## Standalone AI comparison

Six short Vietnamese clips, 333.7 seconds in total, tested independently of the DVI pipeline. The clips are private inputs and are not distributed. Four contain spoken narration and two rely on images or text over music. Each run used low reasoning effort.

| Reviewer | Mean seconds per clip | What the review caught |
|---|---:|---|
| Gemini 4 Hydrogen | 26.3 | Main topic in all six. Condensed some moving subtitles. |
| Gemini 4 Neon | 41.5 | Preserved a discrepancy between speech and a subtitle. |
| Gemini 4 Carbon | 46.3 | Detailed scene text. One small sign could not be verified. |
| GPT-6.3 Astra standalone | Not recorded consistently | Caught a title visible for two frames. Audio reached the model on five first attempts, then six after one retry. |

The three Gemini means are calculated from reported task durations, not elapsed time for a parallel batch. Astra used Codex CLI and local FFmpeg without a video plugin. All four identified the main topic in this sample. There is no word-by-word gold transcript. A short clip and different prompts can change the ranking. These trials do not establish general accuracy, cost, throughput or a performance gain from combining DVI with an assistant.

**Why use DVI with Claude Code or Codex?** If an assistant cannot hear a segment, the local transcript gives it a time-coded starting point. If a subtitle disagrees with speech, you can reopen the exact interval, check the original and keep both readings. Sampling can still miss a two-frame title. No controlled DVI + Claude Code or DVI + Codex speed comparison was run.

[Try the commands and review workflow](assistants.md)

## Same six clips · local baseline

Run `python -m reverse_video.batch inputs --out timing` with the model available locally and an empty output directory. On this M2, the first run took 148.09 seconds of wall time and peaked at 9.48 GiB resident memory. All six clips produced transcript review requests and survey images. Repeating the command against the same directory took 0.46 seconds. This checks reuse of saved results. It does not measure fresh inference or assistant review.

Astra's CLI reported 192,505 tokens across attempts after subtracting cached input from input and adding output (156,209 for successful attempts alone). No equivalent Gemini usage or paired DVI assistant usage was recorded. [Full table](../README.md#benchmark--six-videos)
