# Changelog

## 2026-11-28

- Agent: behaviour self-test step and a checklist of runtime mistakes (object lifetimes, empty containers, blocking
  loops, message fields, exact names).
- `ros2check`: loads every launch file; fails packages ROS cannot find after the build (for example `package.xml`
  without `<export><build_type>`), with the reason.
- bench2: 20-task behaviour benchmark with validated reference solutions; base 18 / 20, fine-tuned 15 / 20.
- Claude Code launcher (`ros2claude`) on the local vLLM server, with the correct context window.
- Fine-tuned adapter merged into the checkpoint and served as `inkling-ros2`.

## 2026-11-27

- First release: reference index, one-shot generator, OpenCode agent workspace kit, OpenHarness packages,
  LoRA training and Brev orchestration, release-facts dataset.
