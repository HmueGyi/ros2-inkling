[Home](index.md) · [What it can build](capabilities.md) · [Writing requests](prompting.md) · [Architecture](architecture.md) · [Benchmarks](benchmarks.md) · [Fine-tuning](fine-tuning.md) · [Results](results.md) · [GitHub](https://github.com/kabilankb/ros2-inkling)

# Architecture

```mermaid
flowchart LR
  U[Request<br/>distro + names + behaviour] --> A
  subgraph A[Agent: OpenCode or Claude Code]
    direction TB
    S[AGENTS.md + ros2-package skill]
  end
  A <-->|OpenAI / Anthropic API| V[Local model server<br/>vLLM or llama.cpp]
  A -->|./tools/ros2ref| R[(Reference index<br/>6,190 docs, per distro)]
  A -->|./tools/ros2check| D[Docker ros:&lt;distro&gt;-ros-base<br/>rosdep, colcon build,<br/>start nodes, load launch files]
  A -->|./tools/ros2exec| D
  D --> W[(Workspace src/)]
  A --> W
```

## Pieces

| Piece | Where | What it does |
|---|---|---|
| Model server | `rag/ros2gen.sh server [ros2\|base]` | Starts the default vLLM server with the `inkling` reasoning and tool-call parsers. Alternatively, point the agent at an existing OpenAI-compatible server such as `llama.cpp` with `ROS2GEN_API`. |
| Workspace kit | `agent/ros2-specialist/` | `template/` (ros2.json, opencode.json), `AGENTS.md` (workflow), `skills/ros2-package/SKILL.md` (layouts and common mistakes), `toolchain/ros2tool.py` (the three tools). |
| `ros2ref` | `toolchain/ros2tool.py ref` | BM25 search over the reference corpus, filtered to the workspace's distro; `show <id>` prints a whole package, file or tutorial. |
| `ros2check` | `toolchain/ros2tool.py check` | In a long-lived container per workspace: `rosdep install`, `colcon build` of the packages changed in the last 3 hours (else the newest one; `--all` for every package), then for each: must be visible to ROS (`ros2 pkg prefix`), every executable must run without crashing and without keeping a CPU core busy while idle (busy loop), every launch file must load. Writes `.harness/verdict.json`. |
| `ros2exec` | `toolchain/ros2tool.py exec` | Runs a command in that container with the workspace sourced (time-limited) and stops whatever it started (`--keep` to leave it running). |
| Isolation | `ros2tool.py` | One container and one `ROS_DOMAIN_ID` per workspace, so workspaces do not see each other's nodes. |
| Launchers | `bin/ros2agent`, `bin/ros2claude` | Create workspaces; open OpenCode or Claude Code on the configured local server. |
| One-shot generator | `rag/ros2gen.py gen` | No agent: retrieve, generate a package in one reply, build, feed errors back up to 3 times. |
| Reference corpus | `dataset/build_dataset.py` | Packages, files and tutorials from ros2/examples, ros2/demos, ROS 2 docs, Nav2, MoveIt 2 and ros2_control, per distro. |

## Workflow the agent follows (AGENTS.md)

1. Search the references with technical keywords; read the best one or two.
2. Write the complete package under `src/<package>/`.
3. `./tools/ros2check` after every change.
4. On failure: read the error, search for the failing API, fix, check again.
5. Test behaviour with `./tools/ros2exec` (echo topics, call services, set parameters) and compare with the request.
6. Finish only on PASS and a matching behaviour test.

## Why a build loop and not just a better model

On the same 10 tasks with the base model: one-shot 4 / 10, with retrieval 7 / 10, agent with retrieval and build
checks 10 / 10 (7 / 10 under the stricter check). Most of the gain comes from letting the model look things up and
test its own work. See [results.md](results.md).

For setup instructions with an existing `llama.cpp` server, see [llama.cpp backend](llama-cpp.md).
