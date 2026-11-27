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

### Fine-tuned vs base: agent benchmark (in progress, 8 of 10 tasks done)

Same 10 tasks, same OpenCode agent and tools; only the served model differs. The base run shared the Spark with
other jobs, so its times are only a rough guide. Build checks = how many times the agent ran `./tools/ros2check`.

| Task | Distro | Base | Fine-tuned |
|---|---|---|---|
| Python service server and client | Jazzy | PASS, 293 s, 6 checks | PASS, 157 s, 1 check |
| C++ composable node | Jazzy | PASS, 228 s, 3 checks | PASS, 309 s, 2 checks |
| C++ package with its own action | Humble | PASS, 250 s, 7 checks | **FAIL**, 303 s, 16 checks |
| Python TF broadcaster with parameters | Humble | PASS, 275 s, 8 checks | PASS, 635 s, 9 checks |
| C++ lifecycle node with launch file | Kilted | PASS, 228 s, 4 checks | PASS, 184 s, 2 checks |
| ros2_control hardware interface | Kilted | PASS, 594 s, 5 checks | PASS, 190 s, 2 checks |
| Python Twist nodes with launch file | Lyrical | PASS, 950 s, 4 checks | PASS, 400 s, 2 checks |
| C++ multithreaded executor | Lyrical | PASS, 649 s, 12 checks | PASS, 351 s, 6 checks |
| Nav2 costmap layer plugin | Jazzy | PASS, 365 s, 4 checks | running |
| Nav2 waypoint follower | Humble | PASS, 811 s, 9 checks | pending |
| **So far (tasks 1-8)** | | **8 / 8, 59 checks** | **7 / 8, 40 checks** |

So far the fine-tuned model reaches a passing package with fewer build attempts (1-2 on most tasks), but it failed
the custom-action task the base model solved: it ran the check 16 times without finding the fix. Answering directly,
it skips its reasoning step, likely because the training examples had reasoning turned off.

Still to run (`eval/run_compare.sh`, `eval/speed_compare.sh`): one-shot generator benchmark, release-facts quiz and
held-out loss for both models, and generation speed for both on an idle GPU. Fine-tuned model during the agent run:
about 70-80 tokens/s for one request, speculative decoding accepting 4.8-6.0 of 7 drafted tokens.

An earlier 448-example run on release facts only moved exact-fact recall from 0% to 7%: fine-tuning
is a poor way to teach facts, which is why the main system uses retrieval.
