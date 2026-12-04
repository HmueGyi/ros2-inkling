# ROS 2 Specialist: a harness for OpenHarness

Turns a coding agent (OpenCode by default) into a ROS 2 package writer that runs on a local
Inkling 2 Mini served by vLLM or another OpenAI-compatible local server. The agent looks up official examples for the chosen distro, writes the
package into `src/`, and builds and starts it in that distro's Docker image until it passes.

## Install (on the machine that runs the agent and Docker)

```bash
curl -fsSL https://opencode.ai/install | bash                      # the agent
curl -fsSL https://harness.autonomous.ai/cli/install.sh | bash      # Harness CLI and daemon
harness login
harness dsh check ~/harness_pkgs/ros2-specialist
harness dsh install ~/harness_pkgs/ros2-specialist --link
harness dsh doctor ros2gen/ros2-specialist
harness start
```

Then **New Harness → ROS 2 Specialist**, choose an empty folder, and ask for a package.
By default, the model server must be up on `localhost:8000` (`~/ros2_rag/ros2gen.sh server`). To use an existing
`llama.cpp` server on this machine instead:

```bash
export ROS2GEN_API=http://127.0.0.1:8081/v1
ros2agent new robot1 jazzy
ros2agent robot1
```

`ros2agent` detects the served model ID and configures OpenCode for it. See [llama.cpp backend setup](../../docs/llama-cpp.md).

To use the agent from VS Code, install the OpenCode extension and run `ros2agent vscode robot1` after setting `ROS2GEN_API`. See [VS Code setup](../../docs/vscode.md).

For the Harness UI instead, set `ROS2GEN_API`, `ROS2GEN_MODEL`, `ROS2_MODEL_NAME`, `ROS2GEN_API_KEY`, and
`ROS2_OPENCODE_MODEL` under `agent.env` in `harness.json`, then reinstall the kit in Harness.

## Without Harness (no sign-in)

Harness needs `harness login`. To skip it, use the `ros2agent` command, which runs OpenCode directly:

```bash
ln -sf ~/harness_pkgs/ros2-specialist/bin/ros2agent ~/.local/bin/ros2agent   # once
ros2agent new robot1 jazzy          # make a workspace
ros2agent robot1                    # chat with the agent in it
ros2agent robot1 "Create a C++ lifecycle node that publishes Temperature at 5 Hz"   # one-shot
ros2agent list                      # workspaces and their last check
```

## Manual workspace

The workspace works on its own with OpenCode:

```bash
mkdir ~/my_ws && cd ~/my_ws
cp -r ~/harness_pkgs/ros2-specialist/template/. .
HARNESS_DSH_DIR=~/harness_pkgs/ros2-specialist sh ~/harness_pkgs/ros2-specialist/toolchain/init-workspace.sh
export ROS2GEN_API=http://localhost:8000/v1
export ROS2GEN_MODEL=thinkingmachines/Inkling-2-Mini
export ROS2_MODEL_NAME="Inkling 2 Mini"
export ROS2GEN_API_KEY=local ROS2_OPENCODE_MODEL=local/ros2
opencode                       # interactive
opencode run "Create a Python package with a talker and a listener on /chatter"
```

For `llama.cpp`, point `ROS2GEN_API` at its `/v1` endpoint, set `ROS2GEN_MODEL` to the ID returned by `/v1/models`, and use
`ROS2_OPENCODE_MODEL=local/inkling-2-mini` for its 294912-token profile.

## What is in the workspace

| Path | Purpose |
|---|---|
| `ros2.json` | target distro: `humble`, `jazzy`, `kilted` or `lyrical` |
| `src/` | the packages the agent writes |
| `tools/ros2ref` | search and show official references for the distro (6,190 documents) |
| `tools/ros2check` | `rosdep install` + `colcon build` in `ros:<distro>-ros-base`, then start each executable for 6 s |
| `tools/ros2exec` | run a command in that container with the workspace sourced |
| `opencode.json` | configures OpenCode for the server in `ROS2GEN_API` and detected model ID |
| `.harness/verdict.json` | written by every `ros2check`; Harness shows it in the pane header |

Build containers are named `ros2ws-<distro>-<hash>` and stay running so installed dependencies are reused.
