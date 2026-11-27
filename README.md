# ros2-inkling

A local coding agent that writes ROS 2 packages and nodes for **Humble, Jazzy, Kilted and Lyrical**, running on
[Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) served by vLLM. The agent looks up official
examples for the target distro, writes the package, then builds and starts it in that distro's Docker image and fixes
it until it passes.

On a 10-task benchmark (services, components, custom actions, lifecycle nodes, ros2_control, Nav2 plugins) the agent
builds and starts **10 of 10** packages, against 4 of 10 for the plain model. See [docs/results.md](docs/results.md).

```
request ──► agent (OpenCode or Claude Code) ──► ./tools/ros2ref    search 6,190 official references for the distro
              │      model: Inkling 2 Mini        ./tools/ros2check  rosdep + colcon build + start each node (Docker)
              │      on vLLM (local GPU)          ./tools/ros2exec   run ros2 commands in the same container
              └──── repeats until ros2check prints PASS
```

## Layout

| Folder | What it is |
|---|---|
| `agent/ros2-specialist/` | The agent workspace kit: instructions (`AGENTS.md`), skill, tools, `ros2agent` (OpenCode) and `ros2claude` (Claude Code on the local model). Also an OpenHarness package. |
| `rag/` | `ros2gen.py`: retrieval index and a one-shot generate-build-fix tool; `ros2gen.sh`: model server control and shortcuts |
| `dataset/` | Builds the reference index and the fine-tuning set from official sources; `releases/` has the release-facts set |
| `training/` | LoRA fine-tuning (1 or 2 GPUs, Docker), the Brev orchestrator, and `merge_lora.py` to bake the adapter into the checkpoint |
| `eval/` | Agent benchmark, release-facts quiz, held-out loss, base-vs-fine-tuned comparison |
| `scripts/` | `fetch_sources.sh`, `build_data.sh`, `install.sh` |

## Requirements

- An NVIDIA GPU machine with Docker and the NVIDIA container runtime. Tested on a DGX Spark (128 GB unified memory).
  Inkling 2 Mini needs about 20 GB for weights; 32 GB or more is recommended.
- Python 3.10+ (standard library only for the tools), git, rsync.
- An agent: [OpenCode](https://opencode.ai) (`curl -fsSL https://opencode.ai/install | bash`) and/or Claude Code.

## Setup

```bash
git clone <this repo> && cd ros2-inkling
./scripts/build_data.sh            # clones the sources (~5.5 GB) and builds rag/corpus.jsonl and the datasets
./scripts/install.sh               # on this machine, or: ./scripts/install.sh user@gpu-host
```

Download the model and start the server (on the GPU machine):

```bash
hf download thinkingmachines/Inkling-2-Mini --local-dir ~/inkling-ft/model
docker pull vllm/vllm-openai:nightly
for d in humble jazzy kilted lyrical; do docker pull ros:$d-ros-base; done
~/ros2_rag/ros2gen.sh server base  # vLLM with tool calling, 35% of GPU memory, 64k context
```

## Use

```bash
ros2agent new my_robot jazzy       # make a workspace (humble | jazzy | kilted | lyrical)
ros2agent my_robot                 # chat with the OpenCode agent
ros2claude my_robot                # or Claude Code, on the same local model (no Anthropic account needed)
ros2agent my_robot "Create a C++ lifecycle node that publishes sensor_msgs/Temperature at 5 Hz"

cd ~/ros2_agent_ws/my_robot
./tools/ros2check                                   # build and start-check everything in src/
./tools/ros2exec --timeout 60 "ros2 run <pkg> <exe>"
./tools/ros2exec "ros2 topic echo /chatter"
```

One-shot generation without an agent:

```bash
~/ros2_rag/ros2gen.sh jazzy "Create a Python package with a talker and a listener on /chatter"
~/ros2_rag/ros2gen.sh run jazzy
```

## Fine-tuning (optional)

The agent works on the base model. A LoRA fine-tune on the ROS 2 code set is in `training/`:

```bash
./scripts/build_data.sh                     # creates training/data/
cd training && ./setup.sh && ./run.sh smoke && ./run.sh   # on a machine with 1-2 large GPUs (about 53 GB per GPU)
python3 merge_lora.py ~/inkling-ft/model out/lora_adapter ~/inkling-ft/model-ros2
~/ros2_rag/ros2gen.sh server ros2           # serve the merged model as "inkling-ros2"
```

`training/brev_orchestrate.sh` runs the whole thing on a rented Brev instance from a laptop: smoke test, training,
copy back, upload to a private Hugging Face repo (`HF_REPO=user/name`), delete the instance.
Whether the fine-tune beats the base model in the agent loop is still being measured; see the results page.

## Data and licences

The code in this repository is licensed under the [Apache License 2.0](LICENSE).

The reference index and training data are built from ros2/examples, ros2/demos and ros2_documentation, Nav2,
MoveIt 2 and ros2_control. Those projects are under Apache 2.0, BSD, LGPL (Nav2) and CC-BY 4.0 (documentation), and
the generated files keep their terms. Inkling 2 Mini is Apache 2.0.
