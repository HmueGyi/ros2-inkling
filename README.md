<div align="center">

# $\color{#00c853}{\text{ros2-inkling}}$

**A local coding agent that writes, builds and tests ROS 2 packages and nodes.**

[![CI](https://github.com/kabilankb/ros2-inkling/actions/workflows/ci.yml/badge.svg)](https://github.com/kabilankb/ros2-inkling/actions/workflows/ci.yml)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![ROS 2](https://img.shields.io/badge/ROS%202-Humble%20%7C%20Jazzy%20%7C%20Kilted%20%7C%20Lyrical-22314E)
![Model](https://img.shields.io/badge/model-Inkling%202%20Mini-6B4FBB)
![Runs on](https://img.shields.io/badge/runs%20on-Dell%20Pro%20Max%20GB10-0076CE)

**[Project page](https://kabilankb.github.io/ros2-inkling/)** · [What it can build](docs/capabilities.md) · [Docs](docs/README.md) · [Results](docs/results.md)

</div>

`ros2-inkling` is a coding agent for creating and validating ROS 2 packages. Describe the node or package you need, and the agent uses references for the target ROS 2 distribution to write the code, build it, run it, and inspect the result. It can revise the package when a build or runtime check fails.

The project includes a reference index built from official ROS 2 packages, examples, tutorials, and selected robotics projects. Its workspace tools provide reference search, Docker-based builds, node startup checks, launch-file checks, and commands for inspecting ROS topics and services.

Inkling 2 Mini is the coding model used in this setup. The agent can use vLLM or another OpenAI-compatible model server, including `llama.cpp`.

## $\color{red}{\text{How it works}}$

1. Create a workspace for a ROS 2 distribution such as Humble or Jazzy.
2. Ask the agent to implement a package or make a change in the workspace.
3. The agent searches the local reference index for distro-specific APIs and examples.
4. It writes package files under `src/` and builds them in the matching ROS Docker image.
5. It starts package executables, loads launch files, and uses ROS commands to check behavior.
6. If a check fails, it can inspect the output, update the code, and run the checks again.

The workspace records its target distribution in `ros2.json`. Build and runtime commands are provided in `tools/`, so ROS 2 does not need to be installed directly on the laptop.

## $\color{red}{\text{What you can ask it to do}}$

For example, ask it to:

- Create a Python or C++ ROS 2 package, node, or launch file.
- Subscribe to a sensor topic, publish messages, or provide a service or action.
- Add parameters, lifecycle behavior, diagnostics, or launch-time configuration.
- Fix a package that fails to build or a node that fails to start.
- Inspect running topics, services, or node output while checking a change.

Be explicit about the target distribution, message types, topic names, rates, and expected behavior. See [request examples](docs/prompting.md) and [tested capabilities](docs/capabilities.md) for guidance.

## $\color{red}{\text{Machine roles}}$

In the laptop setup described here, each machine has a separate job:

| Machine | Role |
|---|---|
| `mr_robot` (`192.168.1.34`) | Runs the Inkling GGUF model through `llama-server` on port `8081`. |
| Laptop | Runs VS Code Chat, holds the ROS workspace, and builds and checks packages in Docker. |

The model server and workspace are separate. Chat requests travel over the LAN to `mr_robot`; ROS package builds and runtime checks happen in Docker on the laptop.

## $\color{red}{\text{Local server setup and VS Code Chat}}$

For step-by-step instructions to prepare the laptop, connect the local `llama.cpp` server on `mr_robot`, configure Inkling in VS Code Chat, and open Humble/Jazzy workspaces, see the [local server setup guide](app/README.md).

## $\color{red}{\text{VS Code Chat with Inkling}}$

After the setup, start `llama-server` on `mr_robot`, then open the Tkinter launcher:

```bash
./run.sh humble
# Or use Jazzy:
./run.sh jazzy
```

In VS Code Chat, select **Inkling 2 Mini** from the model picker. No separate OpenCode chat extension is required. For the one-time model configuration and troubleshooting steps, follow [`app/README.md`](app/README.md).

The launcher provides **Start Humble Workspace** and **Start Jazzy Workspace** buttons. It checks the server and prepares the selected workspace without opening a VS Code window. Copy the workspace path from the launcher and open it in the VS Code window you already use for Chat.

## $\color{red}{\text{Workspace tools}}$

After opening a generated ROS workspace, the agent can use:

| Tool | Purpose |
|---|---|
| `./tools/ros2ref search "<keywords>"` | Search the local references for the workspace's ROS 2 distribution. |
| `./tools/ros2ref show <id>` | Read a selected package, example, or tutorial. |
| `./tools/ros2check` | Build packages, start executables, and load launch files in Docker. |
| `./tools/ros2exec "<command>"` | Run ROS commands in the workspace's container environment. |

These checks help catch build and startup errors. Review behavior that depends on real hardware, timing, or sensors on the target robot.

## $\color{red}{\text{Project documentation}}$

- [Local server and laptop setup](app/README.md)
- [VS Code Chat details](docs/vscode.md)
- [llama.cpp backend](docs/llama-cpp.md)
- [Project documentation index](docs/README.md)
