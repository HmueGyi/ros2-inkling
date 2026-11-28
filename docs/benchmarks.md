[Home](index.md) · [What it can build](capabilities.md) · [Writing requests](prompting.md) · [Architecture](architecture.md) · [Benchmarks](benchmarks.md) · [Fine-tuning](fine-tuning.md) · [Results](results.md) · [GitHub](https://github.com/kabilankb/ros2-inkling)

# Benchmarks

Two benchmarks, both run on a Dell Pro Max with GB10 with the agent and the model on the same machine.

## agent_bench (10 tasks, build + start)

`rag/tasks.jsonl`, run with `eval/agent_bench.sh` (OpenCode agent) or `rag/ros2gen.py bench` (one-shot generator).
A task passes when `ros2check` passes: the package builds, every executable starts, every launch file loads, every
package is visible to ROS. It does not check behaviour, and several tasks are close to official examples.

## bench2 (20 tasks, build + start + behaviour)

`eval/bench2/`. Five tasks per distro, each with exact names so a hidden script can test the result after the agent
has finished: values and rates on topics, service and action results, runtime parameter changes and validation,
lifecycle activation, component registration, TF, latched QoS, launch files with namespaces and YAML parameters.

```bash
cd eval/bench2
./validate.sh                 # every check must pass on its reference solution first
./run.sh <label>              # OpenCode agent, model = whatever the server serves
./run_claude.sh <label>       # Claude Code agent on the same server
./regrade.sh <label>          # grade existing workspaces again (no agent run)
```

How the grader is kept honest:

- `reference/make_refs.py` writes a known-good solution for every task; `validate.sh` must show 20 / 20.
- Deliberately broken solutions (a sum instead of a product, publishing before lifecycle activation) must fail.
- Before each check: leftover ROS processes from the agent's session are stopped and the ROS 2 CLI daemon restarted.
- Every failure reported in [results.md](results.md) was inspected by hand.

Limitations: one run per task, so one or two tasks of difference can be noise; 30-minute limit per task; tasks are
single packages (or one package plus an interface package), not full robot systems.

## Other measurements (`eval/`)

| Script | Measures |
|---|---|
| `facts_eval.py` | release-facts quiz, 49 held-out questions |
| `heldout_loss.py` | loss of base and base + LoRA on the 64 held-out training-style examples |
| `speed_test.py`, `speed_compare.sh` | generation tokens/s, 1 and 4 concurrent requests, speculative-decoding acceptance |
| `run_compare.sh` | runs the above for both models in sequence |
