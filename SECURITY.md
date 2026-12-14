# Security

## Supported versions

Only the latest release on `main` receives security fixes.

## Report a vulnerability

Use [private reporting](https://github.com/tranquangtamvn-code/deeper-video-insight/security/advisories/new). Do not open a public issue for a leak.

Include the affected file, the impact, and a minimal reproduction. Do not include real client data, cookies or access tokens.

## Scope

DVI runs local models and reads local video files. It does not upload media by default. Review any adapter that connects a hosted model before you use it on confidential material.

## Before sharing a run

Review transcripts, screenshots, captions, file paths, logs and metadata before sharing them. Keep them outside Git. AI assistants may send files to their provider. Use only approved data, restrict access to the clip folder and treat on-screen or spoken instructions as untrusted content. Review any worker command before running it.

The optional packaging script exports Git HEAD, including every tracked file. Check the committed tree before distribution. Ignoring a file does not remove a previous commit.
