# $\color{#00c853}{\text{ros2-inkling Repository ရှင်းလင်းချက်}}$

`ros2-inkling` သည် local GPU ပေါ်တွင် `vLLM` ဖြင့် run ထားသော `Inkling 2 Mini` model ကို သုံးပြီး ROS 2 package များနှင့် node များကို ရေးသား၊ build လုပ်၊ Docker container ထဲတွင် စစ်ဆေးပေးသည့် local coding agent စနစ် ဖြစ်ပါသည်။ Humble, Jazzy, Kilted နှင့် Lyrical distro 4 မျိုးကို support လုပ်ထားပါသည်။ (`README.md`, `docs/architecture.md`)

## $\color{red}{\text{စနစ် ဖွဲ့စည်းပုံ}}$

```text
Request (distro + names + behaviour)
   │
   ▼
Agent (OpenCode / Claude Code / Codex) ◄──► vLLM (Inkling 2 Mini / inkling-ros2)
   ├── ./tools/ros2ref   ──► rag/corpus.jsonl (6,190 docs, BM25 per distro)
   ├── ./tools/ros2check ──► Docker ros:<distro>-ros-base (rosdep + colcon + start + launch)
   └── ./tools/ros2exec  ──► Docker ros:<distro>-ros-base (runtime behaviour test)
```

- **Model server** (`rag/ros2gen.sh`): `vllm/vllm-openai:nightly` container (`inkling`) ကို port `8000` တွင် run ပြီး `--reasoning-parser inkling`, `--tool-call-parser inkling`, `dspark` speculative decoding နှင့် 64k context (`MAX_LEN=65536`) ဖြင့် serve လုပ်ပါသည်။
- **Agent harness နှင့် Launchers** (`agent/ros2-specialist/`): OpenCode (`bin/ros2agent`), Claude Code (`bin/ros2claude`), နှင့် OpenHarness manifest များ (`agent/ros2-specialist/harness.json`, `agent/ros2-specialist-claude/harness.json`, `agent/ros2-specialist-codex/harness.json`) ပါဝင်ပါသည်။
- **Isolation** (`agent/ros2-specialist/toolchain/ros2tool.py`): workspace တစ်ခုချင်းစီအတွက် သီးသန့် container (`ros2ws-<distro>-<hash>`) နှင့် workspace path hash မှ ထုတ်ထားသော `ROS_DOMAIN_ID` ကို သုံးထားသဖြင့် workspace အချင်းချင်း ROS 2 node များ မရောထွေးပါ။

## $\color{red}{\text{Agent Workspace နှင့် Tool 3 မျိုး}}$

Agent သည် `agent/ros2-specialist/AGENTS.md` နှင့် `agent/ros2-specialist/skills/ros2-package/SKILL.md` ညွှန်ကြားချက်များအတိုင်း `src/<package_name>/` ထဲတွင် code ရေးပြီး `./tools/` အောက်ရှိ wrapper tool 3 ခုကို သုံးပါသည်။ (`agent/ros2-specialist/toolchain/ros2tool.py`)

### $\color{cyan}{\text{ros2ref ဖြင့် Official Reference ရှာခြင်း}}$

- `./tools/ros2ref search "<keywords>"`: `rag/corpus.jsonl` ထဲမှ workspace ၏ `ros2.json` distro နှင့် ကိုက်ညီသော document များကို BM25 (`rag/ros2gen.py` ရှိ `Index`) ဖြင့် ရှာပေးပါသည်။
- `./tools/ros2ref show <id>`: package တစ်ခုလုံး၊ file တစ်ခု သို့မဟုတ် tutorial တစ်ပုဒ်လုံးကို ဖတ်နိုင်ပါသည်။

### $\color{cyan}{\text{ros2check ဖြင့် Build နှင့် Start စစ်ဆေးခြင်း}}$

1. မကြာသေးမီက ပြင်ထားသော package များ (default 3 နာရီအတွင်း၊ သို့မဟုတ် `--all` / package name) ကို ရွေးပါသည်။
2. Docker container ထဲတွင် `rosdep install` နှင့် `colcon build --packages-up-to ...` ကို run ပါသည်။
3. Package တစ်ခုချင်းစီအတွက် `ros2 pkg prefix` ဖြင့် ROS 2 visibility စစ်ပါသည် (`package.xml` ထဲတွင် `<export><build_type>` ကျန်ခဲ့ခြင်း ရှိမရှိ စစ်ရန်)။
4. `ros2 pkg executables` မှ executable များကို run ကြည့်ပြီး crash ဖြစ်မဖြစ်နှင့် idle အချိန်တွင် CPU 85% နှင့်အထက် busy loop ဖြစ်မဖြစ် (`/proc/<pid>/stat` မှတစ်ဆင့်) စစ်ပါသည်။
5. `share/<pkg>/launch/` ထဲရှိ launch file များကို `ros2 launch` ဖြင့် load စစ်ပြီး `.harness/verdict.json` ကို ထုတ်ပေးပါသည်။

### $\color{cyan}{\text{ros2exec ဖြင့် Behaviour စမ်းသပ်ခြင်း}}$

- `./tools/ros2exec "<command>"`: workspace ၏ `install/setup.bash` ကို source လုပ်ပြီး container ထဲတွင် command များ (`ros2 topic echo`, `ros2 service call` စသည်) ကို run ပါသည်။
- Default timeout 20 seconds (`--timeout` ဖြင့် ပြင်နိုင်) ရှိပြီး `--keep` မထည့်ပါက command မှ စတင်ခဲ့သော process များကို ပြန်သတ်ပေးပါသည်။

## $\color{red}{\text{One-Shot Generator နှင့် Reference Corpus}}$

### $\color{cyan}{\text{rag/ros2gen.py လုပ်ဆောင်ပုံ}}$

Agent loop မသုံးဘဲ one-shot + fix loop အနေဖြင့် သုံးနိုင်သော tool ဖြစ်ပါသည်။ (`rag/ros2gen.py`, `rag/README.md`)

1. User request မှ technical keyword များကို model ထံမှ ထုတ်ယူပြီး BM25 (`retrieve`) ဖြင့် distro အလိုက် example များ ရှာပါသည်။
2. Context ထဲ example များ ထည့်ပြီး complete package generate လုပ်ခိုင်းပါသည်။
3. `~/ros2gen_ws/<distro>/<run>/src/` ထဲ ရေးပြီး `ros2gen-<distro>` container ထဲတွင် `colcon build` + executable start check လုပ်ပါသည်။
4. Error ရှိပါက model ထံ error ပြန်ပို့ပြီး `--fix` round (default 3 ကြိမ်) အထိ ပြင်ခိုင်းပါသည်။

### $\color{cyan}{\text{Dataset တည်ဆောက်ပုံ}}$

`scripts/fetch_sources.sh` နှင့် `scripts/build_data.sh` တို့က `dataset/build_dataset.py` နှင့် `dataset/releases/build.py` တို့ကို run ပြီး source များမှ data ထုတ်ပေးပါသည်။ (`dataset/build_dataset.py`, `training/README.md`)

- **Sources**: `ros2/examples`, `ros2/demos`, `ros2_documentation`, `navigation2`, `navigation2_tutorials`, `docs.nav2.org`, `moveit2`, `moveit2_tutorials`, `ros2_control`, `ros2_controllers`, `ros2_control_demos`
- **Outputs**: `rag/corpus.jsonl` (6,190 documents) နှင့် `training/data/` ထဲရှိ JSONL training/eval set များ (`ros2_code_train.jsonl`, `ros2_code_eval.jsonl`, `ros2_releases_train.jsonl`, `ros2_releases_eval.jsonl`)။

## $\color{red}{\text{Fine-Tuning နှင့် Benchmark ရလဒ်များ}}$

### $\color{cyan}{\text{LoRA Fine-Tuning}}$

- `training/train.py`, `training/setup.sh`, `training/run.sh`, `training/merge_lora.py` တို့သည် `thinkingmachines/Inkling-2-Mini` အပေါ် LoRA (`LORA_R=32`, `MAX_TOKENS=8192`, `LR=1e-4`, 1 epoch) train လုပ်ရန်နှင့် adapter merge လုပ်ရန် ဖြစ်ပါသည်။ (`training/README.md`, `docs/results.md`)
- 2x RTX PRO 6000 Blackwell (Brev) ပေါ်တွင် examples 3,694 ခု (~5.2M tokens) ဖြင့် train ခဲ့ပြီး held-out loss 0.718 မှ **0.603** သို့ ကျဆင်းခဲ့ပါသည်။ (`docs/results.md`)

### $\color{cyan}{\text{Behaviour Benchmark ရလဒ်}}$

`eval/bench2/` တွင် distro 4 မျိုးမှ task 20 ခု (`tasks.jsonl`) ကို `grade.sh` နှင့် `checks/t01.sh` – `t20.sh` တို့ဖြင့် **Builds**, **Starts**, **Behaves correctly** 3 ဆင့် စစ်ဆေးထားပါသည်။ (`eval/bench2/README.md`, `docs/results.md`)

| Model | Builds | Starts | Behaves correctly | Speed (1 request) |
|---|---|---|---|---|
| Inkling 2 Mini (base) | 19 / 20 | 19 / 20 | **18 / 20** | 47.4 tok/s |
| Inkling 2 Mini + ROS 2 LoRA | 19 / 20 | 19 / 20 | **15 / 20** | 55.2 tok/s |

- Fine-tuned model သည် token ထုတ်နှုန်း ~16% ပိုမြန်လာသော်လည်း training example များတွင် reasoning ပိတ်ထားခဲ့သဖြင့် reasoning step ပျောက်ကာ C++ semantic bug များ ပိုဖြစ်တတ်ပါသည်။
- ထို့ကြောင့် agent ထဲတွင် **base model** ကို သုံးရန် `docs/results.md` တွင် အကြံပြုထားပါသည်။

## $\color{red}{\text{စတင်အသုံးပြုရန် Command များ}}$

1. Source များ clone လုပ်ပြီး corpus နှင့် training data တည်ဆောက်ရန် (`Makefile`):
   ```bash
   make sources
   make data
   ```
2. Tools များ install လုပ်ပြီး static lint စစ်ရန် (`scripts/install.sh`, `scripts/lint.sh`):
   ```bash
   make install
   make lint
   ```
3. Model server စတင်ပြီး agent workspace သုံးရန် (`rag/ros2gen.sh`, `agent/ros2-specialist/bin/ros2agent`):
   ```bash
   ~/ros2_rag/ros2gen.sh server base
   ros2agent new my_robot jazzy
   ros2agent my_robot
   ```

References:
- `README.md`
- `Makefile`
- `docs/architecture.md`
- `docs/results.md`
- `agent/ros2-specialist/README.md`
- `agent/ros2-specialist/AGENTS.md`
- `agent/ros2-specialist/harness.json`
- `agent/ros2-specialist-claude/harness.json`
- `agent/ros2-specialist-codex/harness.json`
- `agent/ros2-specialist/bin/ros2agent`
- `agent/ros2-specialist/toolchain/ros2tool.py`
- `rag/README.md`
- `rag/ros2gen.sh`
- `rag/ros2gen.py`
- `dataset/build_dataset.py`
- `training/README.md`
- `eval/bench2/README.md`
- `eval/bench2/grade.sh`
- `scripts/install.sh`
- `scripts/lint.sh`
