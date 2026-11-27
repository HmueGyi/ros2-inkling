# bench2: behaviour benchmark

20 ROS 2 tasks, 5 per distro (Humble, Jazzy, Kilted, Lyrical), each with exact names so a hidden script can test
what the agent built. Each task is graded three ways: it **builds**, it **starts** (every executable runs and every
launch file loads, via `ros2check`), and it **behaves** as asked (`checks/tNN.sh`, run after the agent finishes).

| File | Purpose |
|---|---|
| `tasks.jsonl` | the 20 requests given to the agent |
| `checks/tNN.sh` | behaviour check per task (feeds inputs, calls services/actions/lifecycle, reads topics and TF) |
| `lib.sh`, `bench_get.py`, `bench_pub.py` | helpers the checks use inside the build container |
| `grade.sh <workspace> <task>` | grade one workspace |
| `reference/make_refs.py` | known-good solutions; `validate.sh` grades them, and every check must pass on them |
| `run.sh <label>` | run the agent on all tasks with the model the server is serving, then grade |
| `run_all.sh` | fine-tuned model, then base model |

Checks cover: topic values and rates, string processing, services, a two-package custom service, custom messages,
custom actions with feedback, runtime parameter changes and parameter validation, lifecycle activation, rclcpp
component registration, moving and static TF, transient-local QoS, launch files with namespaces and YAML parameters,
and multi-node pipelines.
