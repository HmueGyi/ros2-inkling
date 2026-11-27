# Results

All measured on a DGX Spark (GB10) serving Inkling 2 Mini with vLLM, November 2026.
"Pass" means the package builds with colcon in the distro's `ros:<distro>-ros-base` image and every executable
starts without crashing for 6 seconds. It does not check behaviour. Each benchmark is the 10 tasks in
`rag/tasks.jsonl`, run once, so a difference of one or two tasks can be noise.

## Package generation, base model

| Approach | Build and start |
|---|---|
| One-shot generator, no retrieval (`ros2gen.py bench --no-rag`) | 4 / 10 |
| One-shot generator with retrieval (`ros2gen.py bench`) | 7 / 10 |
| OpenCode agent with retrieval and build tools (`eval/agent_bench.sh`) | **10 / 10** |

| Task | Distro | Agent time | Build checks |
|---|---|---|---|
| Python service server and client | Jazzy | 5 min | 6 |
| C++ composable node | Jazzy | 4 min | 3 |
| C++ package with its own action | Humble | 4 min | 7 |
| Python TF broadcaster with parameters and launch file | Humble | 5 min | 8 |
| C++ lifecycle node with launch file | Kilted | 4 min | 4 |
| ros2_control hardware interface | Kilted | 10 min | 5 |
| Python Twist publisher and subscriber with launch file | Lyrical | 16 min | 4 |
| C++ multithreaded executor node | Lyrical | 11 min | 12 |
| Nav2 costmap layer plugin | Jazzy | 6 min | 4 |
| Nav2 waypoint follower | Humble | 14 min | 9 |

## Fine-tuning

LoRA r=32 on the language model's attention projections, 1 epoch over 3,694 examples (5.2M tokens),
2x RTX PRO 6000 Blackwell on Brev, 1,370 tokens/s, 36 min of training, about $10 including setup.
Held-out loss after training: 0.60 (perplexity 1.83) on 64 examples. See `brev_summary.json`, `brev_samples.json`.

Fine-tuned vs base comparison (agent benchmark, one-shot benchmark, release-facts quiz, held-out loss):
in progress, run with `eval/run_compare.sh`. First agent-benchmark tasks: the fine-tuned model passed the
service and composable-node tasks with fewer build checks, and failed the custom-action task the base model passed.
Answering directly, it skips its reasoning step (training examples had reasoning off).

An earlier 448-example run on release facts only moved exact-fact recall from 0% to 7%: fine-tuning
is a poor way to teach facts, which is why the main system uses retrieval.
