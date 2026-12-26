# Agent guide

This repo is general-video-gen (`vgen`): YAML spec in, narrated video out.

Any coding agent (Codex, Gemini CLI, Cursor, Copilot, Claude Code, ...) should read
[skills/video-gen/SKILL.md](skills/video-gen/SKILL.md) before making or changing a video. It holds the
whole method: plan, script, record, cut, build, check. Agents that support the open Agent Skills format
load it on their own once `install.sh` has copied it into their skills folder.

After changing code, run `python -m unittest discover tests`.

Docs: [docs/spec.md](docs/spec.md), [docs/workflow.md](docs/workflow.md), [docs/recording.md](docs/recording.md).
