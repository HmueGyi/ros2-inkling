# ros2gen: ROS 2 package generator with retrieval and a build-and-fix loop

Runs next to vLLM serving `thinkingmachines/Inkling-2-Mini` by default. Any OpenAI-compatible endpoint, including
`llama.cpp`, can be used by setting `ROS2GEN_API`, `ROS2GEN_MODEL`, and `ROS2GEN_BACKEND=external`.

```bash
python3 ros2gen.py gen --distro jazzy "Create a Python package with a talker that publishes String on /chatter at 2 Hz"
python3 ros2gen.py search --distro humble "nav2 costmap plugin"
python3 ros2gen.py bench tasks.jsonl            # with retrieval
python3 ros2gen.py bench tasks.jsonl --no-rag   # plain model, for comparison
```

For an already-running `llama.cpp` server, bypass the vLLM launcher:

```bash
ROS2GEN_BACKEND=external \
ROS2GEN_API=http://localhost:8081/v1 \
ROS2GEN_MODEL=inkling-2-mini \
./ros2gen.sh jazzy "Create a Python package with a talker on /chatter"
```

Steps for each request: find official examples for that distro, generate the package, write it to
`~/ros2gen_ws/<distro>/<run>/src/<package>`, run `rosdep install` and `colcon build` in the `ros:<distro>-ros-base`
container, start each executable for 6 seconds, and send any error back to the model (up to `--fix` rounds, default 3).

- `corpus.jsonl`: 6,190 reference documents (packages, files, tutorials) for Humble, Jazzy, Kilted and Lyrical,
  from ros2/examples, demos, the ROS 2 docs, Nav2, MoveIt 2 and ros2_control. Rebuild with `../build_dataset.py`.
- Settings by environment variable: `ROS2GEN_API` (default `http://localhost:8000/v1`), `ROS2GEN_MODEL`,
  `ROS2GEN_BACKEND` (`vllm` by default or `external` to use an existing server),
  `ROS2GEN_WS` (default `~/ros2gen_ws`), `ROS2GEN_CORPUS`.
- Build containers are named `ros2gen-<distro>` and stay running so installed dependencies are reused.
  Remove them with `docker rm -f ros2gen-jazzy` and so on.

"Success" means the package builds and every executable either keeps running for 6 seconds or exits cleanly.
It does not check that the node behaves as requested.
