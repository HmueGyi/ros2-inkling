---
layout: default
title: ros2-inkling
---

Describe a ROS 2 package; a coding agent running on your own GPU looks up official examples for your distro,
writes the package, builds it in that distro's Docker image, starts every node and launch file, and fixes it until it
works. Model: [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini) on vLLM. Distros: **Humble,
Jazzy, Kilted, Lyrical**.

[Source code on GitHub](https://github.com/kabilankb/ros2-inkling) ·
[Architecture](architecture.md) · [Writing requests](prompting.md) · [Benchmarks](benchmarks.md) ·
[Fine-tuning](fine-tuning.md) · [All results](results.md)

## How it works

| Step | Tool |
|---|---|
| 1. Look up official examples for the target distro | `ros2ref`: search over 6,190 packages, files and tutorials from ros2 examples and demos, ROS 2 docs, Nav2, MoveIt 2, ros2_control |
| 2. Write the complete package | the agent (OpenCode or Claude Code) on the local model |
| 3. Build and smoke-test | `ros2check`: rosdep + colcon in `ros:<distro>-ros-base`; every package visible to ROS, every node starts, every launch file loads |
| 4. Test behaviour and fix | `ros2exec`: echo topics, call services, set parameters, compare with the request |

## Results

20 tasks with hidden behaviour checks (values on topics, service and action results, runtime parameters, lifecycle,
TF, QoS, launch files), validated against reference solutions. OpenCode agent, one run per task.

| Model | Builds | Starts | Behaves correctly | Speed (1 request) |
|---|---|---|---|---|
| Inkling 2 Mini (base) | 19 / 20 | 19 / 20 | **18 / 20** | 47 tok/s |
| Inkling 2 Mini + ROS 2 LoRA | 19 / 20 | 19 / 20 | **15 / 20** | 55 tok/s |

On an earlier 10-task benchmark with the base model: one-shot generation 4 / 10, with retrieval 7 / 10, the full
agent 10 / 10 (7 / 10 under the stricter check). Most of the gain comes from letting the model look things up and test
its own work. Details and every failure, task by task: [results](results.md).

## Example request

```text
ROS 2 Jazzy, C++ package `battery_monitor`: subscribe to sensor_msgs/msg/BatteryState on /battery,
publish std_msgs/msg/Bool on /battery_low (true below 20%) at 1 Hz. Prove it works by publishing 10%
and showing /battery_low is true.
```

More in [Writing requests](prompting.md).

## Quick start

```bash
git clone https://github.com/kabilankb/ros2-inkling && cd ros2-inkling
make data && make install
hf download thinkingmachines/Inkling-2-Mini --local-dir ~/inkling-ft/model
~/ros2_rag/ros2gen.sh server base
ros2agent new my_robot jazzy && ros2agent my_robot
```

Needs an NVIDIA GPU machine with Docker and the NVIDIA container runtime (tested on a DGX Spark), Python 3.10+, and
OpenCode or Claude Code. Full instructions in the [README](https://github.com/kabilankb/ros2-inkling#readme).

## License

Code under the [Apache License 2.0](https://github.com/kabilankb/ros2-inkling/blob/main/LICENSE). Generated data keeps
the licences of its sources (Apache 2.0, BSD, LGPL, CC-BY 4.0).
