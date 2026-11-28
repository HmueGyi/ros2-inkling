# Contributing

Thanks for helping. The most useful contributions are:

1. **Requests the agent gets wrong.** Open a "Package the agent gets wrong" issue with the exact request, the
   distro and what went wrong. Good ones become bench2 tasks.
2. **New bench2 tasks.** Add a line to `eval/bench2/tasks.jsonl`, a check in `eval/bench2/checks/<id>.sh` and a
   reference solution in `eval/bench2/reference/make_refs.py`. Run `./eval/bench2/validate.sh` on the GPU machine:
   the check must pass on the reference, and should fail on a deliberately broken copy.
3. **Skill and tool fixes.** Mistakes the agent repeats belong in `agent/ros2-specialist/skills/ros2-package/SKILL.md`;
   problems `ros2check` misses belong in `agent/ros2-specialist/toolchain/ros2tool.py`.

## Before opening a pull request

```bash
make lint
```

If the change can affect benchmark scores, say so in the pull request and include before/after numbers.

## Conventions

- Shell scripts: `#!/usr/bin/env bash`, `set -uo pipefail`, a usage comment at the top.
- Python tools in `agent/` and `rag/` use the standard library only.
- Keep machine-specific values (hosts, user names, tokens) out of the repository; use environment variables.
