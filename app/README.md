# $\color{#00c853}{\text{Inkling Thinker Setup}}$

ဒီ folder က laptop မှာ repo ကို install လုပ်၊ `mr_robot` ပေါ်က `llama.cpp` server ကိုစစ်၊ ROS 2 Humble/Jazzy workspace ကို VS Code မှာဖွင့်ဖို့ Bash scripts ပေးထားပါတယ်။ Chat ကို VS Code ရဲ့ OpenCode extension ထဲမှာပဲလုပ်ပါတယ်။ Streamlit၊ browser UI၊ Python virtual environment မလိုပါ။

## $\color{red}{\text{စက်တာဝန်ခွဲခြားပုံ}}$

- `mr_robot` (`192.168.1.34`) — သင်ပေးထားတဲ့ `llama-server` command နဲ့ model inference ကို run ပါ။
- Laptop — ဒီ repo၊ OpenCode CLI၊ VS Code extension၊ Docker နဲ့ ROS package build/check ကို run ပါ။
- VS Code OpenCode chat — request ပို့ပြီး workspace ဖိုင်တွေကိုပြင်ပါ။ Package build ကို workspace ရဲ့ `tools/ros2check` က laptop Docker ထဲက `ros:humble-ros-base` သို့မဟုတ် `ros:jazzy-ros-base` နဲ့လုပ်ပါတယ်။

## $\color{red}{\text{လိုအပ်သော dependency များ}}$

| Dependency | အကြောင်းရင်း |
|---|---|
| Ubuntu 22.04 (Jammy) | ROS 2 Humble container နှင့်ကိုက်ညီသော laptop host |
| Ubuntu 24.04 (Noble) | ROS 2 Jazzy အတွက်အကြံပြု host; Jazzy container ကို Ubuntu 22.04 က Docker ဖြင့်လည်း run နိုင်သည် |
| Python 3.10+ | repo build/install scripts အတွက်; ROS runtime ကို container ထဲမှာပဲ run ပါသည် |
| `make`, `git`, `curl`, `ca-certificates` | repo data/install၊ OpenCode CLI နဲ့ server ချိတ်ခြင်း |
| Docker Engine/CLI နှင့် လက်ရှိ user အတွက် Docker access | Humble/Jazzy ROS build container များ |
| VS Code နှင့် `code` CLI | OpenCode extension install/ဖွင့်ရန် |
| OpenCode v2 CLI | VS Code extension ရဲ့ local agent/runtime |
| Network | repository index မရှိသေးချိန် ROS upstream repos clone၊ extensions/containers download၊ `mr_robot` API သုံးရန် |

`app/requirements.txt` ထဲမှာ third-party Python package မပါပါ။ `app/.install_env.sh` နဲ့ `app/run.sh` သည် Bash၊ `curl`, `python3` standard library ကိုသုံးတာကြောင့် `pip install`, Streamlit သို့မဟုတ် venv မလိုပါ။ `make data` လုပ်ရပါက repo က Python standard library ပဲသုံးပြီး ROS 2 upstream repository များကို download လုပ်ပါတယ်။

Laptop မှာ ROS 2 Humble/Jazzy ကို `apt` ဖြင့် သီးခြား install လုပ်စရာမလိုပါ။ `ros2-inkling` က build နဲ့ check ကို သက်ဆိုင်ရာ Docker image ထဲမှာလုပ်ပါတယ်။ Humble ကို Ubuntu 22.04/Jammy, Jazzy ကို Ubuntu 24.04/Noble image ဖြင့် run ပါမယ်။

Docker သုံးခွင့်မရှိပါက `docker info` အရင်အောင်မြင်ရပါမယ်။ Ubuntu မှာ Docker ကို install လုပ်ပြီး user ကို `docker` group ထည့်ပြီးနောက် logout/login ပြန်လုပ်ရန်လိုနိုင်ပါတယ်။ `app/.install_env.sh` က machine-wide package သို့မဟုတ် Docker group ကို sudo နဲ့ အလိုအလျောက်မပြင်ပါ။

Ubuntu မှာ အခြေခံ package များမရှိပါက-

```bash
sudo apt update
sudo apt install -y build-essential git curl ca-certificates python3
```

Docker Engine ကို [Docker official Ubuntu instructions](https://docs.docker.com/engine/install/ubuntu/) အတိုင်းသီးခြားတပ်ပါ။ VS Code နဲ့ `code` CLI ကို [VS Code official Linux install](https://code.visualstudio.com/docs/setup/linux) အတိုင်းတပ်ပါ။

## $\color{red}{\text{တစ်ကြိမ်တည်း ပြင်ဆင်ရန်}}$

Repo root ကနေ run ပါ။ `both` က Humble နဲ့ Jazzy image နှစ်ခုလုံးကို pull လုပ်ပါမယ်။ Disk အနည်းငယ်သုံးလိုပါက တစ်ခုကိုရွေးပါ။

```bash
cd ~/Desktop/Git/ros2-inkling
app/.install_env.sh both
# သို့မဟုတ်: app/.install_env.sh humble
# သို့မဟုတ်: app/.install_env.sh jazzy
```

Script သည် လိုအပ်သော command များ၊ Python version၊ Docker access ကိုစစ်ပြီး OpenCode v2 CLI နဲ့ main Marketplace extension (`sst-dev.opencode`) ကို install လုပ်ပါတယ်။ ရှိနေပါက မထိန်းသိမ်းတော့သော Beta extension (`sst-dev.opencode-v2`) ကို ဖယ်ရှားပါတယ်။ Main extension ကို လက်ရှိ VS Code user ရဲ့ extension directory ထဲသိမ်းပြီး OpenCode အတွက် user-data profile သီးခြားသုံးပါတယ်။ ပြီးရင် ရွေးထားတဲ့ ROS image များ pull လုပ်ကာ `rag/corpus.jsonl` မရှိမှသာ `make data` ပြီး `make install` ကို local laptop ပေါ်မှာ run ပါတယ်။ `HOST` မပေးပါ။ ပထမ `make data` က ROS 2 reference sources အများအပြား (ခန့်မှန်း 5.5 GB) clone လုပ်နိုင်လို့ အချိန်နဲ့ disk လိုပါတယ်။

## $\color{red}{\text{Server ချိတ်ပြီး VS Code chat ဖွင့်ရန်}}$

`mr_robot` မှာ သင်ပေးထားတဲ့ `llama-server` ကို အရင်ဖွင့်ထားပါ။ Laptop မှာ မော်ဒယ်နဲ့ distro ရွေးပြီး run ပါ-

```bash
# Humble (repo root မှ run)
./run.sh humble

# Jazzy
./run.sh jazzy
```

`run.sh` က repo folder ကိုအရင်ဝင်ပြီး `ROS2GEN_API=http://192.168.1.34:8081/v1 app/run.sh humble` ကိုခေါ်ပေးပါတယ်။ Endpoint မတူလျှင် `ROS2GEN_API` ကို အစားထိုးသတ်မှတ်နိုင်ပါတယ်။

Script က `/v1/models` မှ model ID ကိုယူ၊ endpoint မရလျှင် သက်ဆိုင်ရာ error ပြပြီးရပ်၊ workspace မရှိသေးလျှင်ဖန်တီးကာ သီးခြား VS Code profile မှတဆင့်ဖွင့်ပါမယ်။ ဒါကြောင့် ဖွင့်ပြီးသား VS Code ကိုပိတ်စရာမလိုဘဲ API environment variables ကို extension ဆီရောက်စေပါတယ်။ Default workspace တွေက `~/ros2_agent_ws/inkling_humble` နဲ့ `~/ros2_agent_ws/inkling_jazzy`. Workspace name ပြောင်းရန် ဒုတိယ argument ပေးပါ-
Script က `/v1/models` မှ model ID ကိုယူ၊ endpoint မရလျှင် သက်ဆိုင်ရာ error ပြပြီးရပ်၊ workspace မရှိသေးလျှင်ဖန်တီးကာ သီးခြား VS Code profile မှတဆင့်ဖွင့်ပါမယ်။ OpenCode က endpoint/model ကို private config မှဖတ်လို့ VS Code process ထဲ environment variable မရောက်ခြင်းအပေါ် မမှီခိုပါ။ Config သည် `~/.local/share/ros2-inkling-vscode/workspace-configs/` အောက်မှာ permission `600` နဲ့ရှိပြီး workspace ထဲက `opencode.json` က symlink အဖြစ်ညွှန်းပါတယ်။ `llama-server` ရဲ့ `/slots` endpoint ရနိုင်လျှင် `--parallel 1` အတွက် request လက်ရှိလုပ်နေမနေကို warning ပြပါမယ်။ Default workspace တွေက `~/ros2_agent_ws/inkling_humble` နဲ့ `~/ros2_agent_ws/inkling_jazzy`. Workspace name ပြောင်းရန် ဒုတိယ argument ပေးပါ-

```bash
./run.sh humble my_robot_humble
```

Server မှာ `--api-key` သတ်မှတ်ထားမှသာ key ကို environment ကပေးပါ-

```bash
ROS2GEN_API=http://192.168.1.34:8081/v1 \
ROS2GEN_API_KEY='your-server-key' \
app/run.sh humble
```

OpenCode ကို Linux မှာ `Ctrl+Escape` နှိပ်ပါ၊ သို့မဟုတ် `Ctrl+Shift+P` → `Open opencode` ကိုရွေးပါ။ Main extension က integrated terminal ထဲ OpenCode TUI ကိုဖွင့်ပေးပါတယ်။ `OpenCode Beta` ရဲ့ Activity Bar view မှ “There is no data provider registered...” ပေါ်လျှင် Beta extension ကို uninstall လုပ်ပြီး VS Code ကို reload လုပ်ပါ။ ROS 2 အလုပ်ကို OpenCode prompt မှာတောင်းပါ။ Request ထဲမှာ `ROS 2 Humble` သို့မဟုတ် `ROS 2 Jazzy` ကိုအတိအကျရေးပါ။ Build/check အတွက် `./tools/ros2check` က laptop ပေါ်ရှိ Docker ကိုသုံးပါမယ်။ Gazebo Harmonic simulation ကိုပါစမ်းမယ်ဆို request မှာ Gazebo Harmonic ကိုပါ ဖော်ပြပါ၊ သက်ဆိုင်ရာ package ပါမပါ build log နဲ့စစ်ပါ။

## $\color{red}{\text{Theme နဲ့ model config}}$

Workspace template က `Default Dark Modern` အခြေခံ slate နောက်ခံ၊ muted teal/sage accent နဲ့ lavender keyword color သုံးပါတယ်။ Theme က workspace setting ဖြစ်လို့ ဒီ ROS workspace တွေမှာပဲသက်ရောက်ပါတယ်။ `.vscode/extensions.json` က OpenCode extension ကို recommend လုပ်ပါတယ်။ `opencode.json` မှာ llama.cpp အတွက် `max_tokens: 8192` နဲ့ 294912 context profile ပါပါတယ်။

`app/requirements.txt` ကို dependency inventory အဖြစ်ထားပြီး third-party package မထည့်ထားပါ။ Setup အတွက် app-specific Python library မလိုပါ။

References:
- `app/.install_env.sh`
- `app/run.sh`
- `app/requirements.txt`
- `scripts/build_data.sh`
- `scripts/install.sh`
- `agent/ros2-specialist/template/opencode.json`
- `agent/ros2-specialist/template/.vscode/settings.json`
- `agent/ros2-specialist/template/.vscode/extensions.json`
- [OpenCode CLI install](https://opencode.ai/docs/)
- [OpenCode VS Code extension](https://marketplace.visualstudio.com/items?itemName=sst-dev.opencode)
- [ROS 2 Humble Ubuntu install requirements](https://docs.ros.org/en/humble/Installation/Alternatives/Ubuntu-Development-Setup.html)
- [ROS 2 Jazzy Ubuntu install requirements](https://docs.ros.org/en/jazzy/Installation/Alternatives/Ubuntu-Development-Setup.html)
