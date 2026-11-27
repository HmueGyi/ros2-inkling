# ROS 2 Specialist: a harness for OpenHarness

Turns a coding agent (OpenCode by default) into a ROS 2 package writer that runs on a local
Inkling 2 Mini served by vLLM. The agent looks up official examples for the chosen distro, writes the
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
The model server must be up on `localhost:8000` (`~/ros2_rag/ros2gen.sh server`, started with
`--enable-auto-tool-choice --tool-call-parser inkling`).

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
opencode                       # interactive
opencode run "Create a Python package with a talker and a listener on /chatter"
```

## What is in the workspace

| Path | Purpose |
|---|---|
| `ros2.json` | target distro: `humble`, `jazzy`, `kilted` or `lyrical` |
| `src/` | the packages the agent writes |
| `tools/ros2ref` | search and show official references for the distro (6,190 documents) |
| `tools/ros2check` | `rosdep install` + `colcon build` in `ros:<distro>-ros-base`, then start each executable for 6 s |
| `tools/ros2exec` | run a command in that container with the workspace sourced |
| `opencode.json` | points OpenCode at the local vLLM server |
| `.harness/verdict.json` | written by every `ros2check`; Harness shows it in the pane header |

Build containers are named `ros2ws-<distro>-<hash>` and stay running so installed dependencies are reused.
