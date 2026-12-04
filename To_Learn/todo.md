# $\color{#00c853}{\text{mr robot Server နှင့် Laptop ခွဲသုံးရန်}}$

`mr_robot` သည် `llama-server` ကိုပဲ run မည်။ Laptop သည် `ros2-inkling` agent၊ Docker၊ ROS 2 Humble package build/test နှင့် Gazebo Harmonic simulation ကို run မည်။ ဒါကြောင့် laptop က `127.0.0.1` မဟုတ်ဘဲ server ၏ LAN IP `192.168.1.34` ကို ချိတ်ရမည်။

## $\color{red}{\text{၁။ mr robot ပေါ်မှာ Model Server စစ်ရန်}}$

သင့် `mr_robot` ပေါ်တွင် လက်ရှိအသုံးပြုထားသော server command က အောက်ပါအတိုင်းဖြစ်သည်။ Server run နေပြီးသားဆို ထပ်မ run ပါနှင့်။

```bash
cd "$HOME/tools/inkling-llama"
export LD_LIBRARY_PATH="$HOME/tools/inkling-llama/cuda13-libs/nvidia/cu13/lib"

./llama.cpp/llama-server \
  --model "$HOME/models/Inkling-2-Mini-GGUF/Inkling-2-Mini-UD-Q4_K_XL.gguf" \
  --mmproj "$HOME/models/Inkling-2-Mini-GGUF/mmproj-F16.gguf" \
  --ctx-size 294912 \
  --ubatch-size 256 \
  -ctk q8_0 -ctv q8_0 \
  --parallel 1 \
  --alias inkling-2-mini \
  --host 0.0.0.0 \
  --port 8081
```

Server အလုပ်လုပ်နေကြောင်း `mr_robot` ပေါ်တွင် စစ်ရန်-

```bash
curl -fsS http://127.0.0.1:8081/v1/models
ss -lnt | grep ':8081'
```

ဒီ command က `--host 0.0.0.0 --port 8081` ဖြင့် LAN မှ ချိတ်နိုင်အောင်လုပ်ထားပြီး API key မသတ်မှတ်ထားပါ။ ယုံကြည်ရသော LAN ထဲမှာသာ အသုံးပြုပါ။

## $\color{red}{\text{၂။ Laptop ပေါ်မှာ ros2-inkling တပ်ဆင်ရန်}}$

အောက်ပါ command များကို repo checkout ရှိသော laptop ပေါ်တွင် run ပါ။

```bash
cd ~/Desktop/Git/ros2-inkling

if [ ! -f rag/corpus.jsonl ]; then
  make data
fi

make install

# VS Code တွင် OpenCode ကို သုံးရန်
code --install-extension sst-dev.opencode-v2

if ! docker image inspect ros:humble-ros-base >/dev/null 2>&1; then
  docker pull ros:humble-ros-base
fi
```

`docker pull` က optional ဖြစ်သည်။ Image မရှိလျှင် ပထမ `ros2check` လုပ်ချိန်မှာ Docker က pull လုပ်ပေးမည်။ အပေါ်က conditional က image ကို ကြိုတင်ရယူရန်သာဖြစ်သည်။ `make install` နဲ့ Docker image ကို laptop ပေါ်မှာပဲ ပြင်ဆင်ပါ။ `HOST` မသတ်မှတ်ပါနှင့်။ Workspace ကို `humble` ဖြင့်ဖန်တီးပါ။

## $\color{red}{\text{၃။ Laptop မှ mr robot Server ချိတ်ရန်}}$

```bash
export ROS2GEN_API=http://192.168.1.34:8081/v1

# Server မှာ --api-key သတ်မှတ်ထားမှသာ ဒီ variable ကိုဖွင့်ပါ။
# export ROS2GEN_API_KEY='server မှာ သတ်မှတ်ထားတဲ့ key'

if [ -n "${ROS2GEN_API_KEY:-}" ]; then
  curl -fsS -H "Authorization: Bearer $ROS2GEN_API_KEY" "$ROS2GEN_API/models"
else
  curl -fsS "$ROS2GEN_API/models"
fi
ros2agent new llama_ros2_test humble
ros2agent vscode llama_ros2_test
```

`ros2agent vscode llama_ros2_test` ကို run မလုပ်မီ ဖွင့်ထားသော VS Code window အားလုံးကို ပိတ်ပါ။ ဒီ command က server endpoint ကို စစ်ပြီး VS Code ကိုပြန်ဖွင့်ပါမယ်။ VS Code extension setup အသေးစိတ်ကို `docs/vscode.md` တွင်ကြည့်ပါ။

Workspace အသစ်တွင် `Default Dark Modern` အခြေခံထားသော teal/sage/lavender အရောင်အပြင်အဆင်ကို အလိုအလျောက် သုံးပါမယ်။ ရှိပြီးသား workspace အတွက် `agent/ros2-specialist/template/.vscode/settings.json` ကို workspace ရဲ့ `.vscode/settings.json` ထဲ ကူးပါ။

`/v1/models` အဖြေထဲတွင် `inkling-2-mini` ရှိကြောင်း စစ်ပါ။ Workspace ရှိပြီးသားဆို `ros2agent new` ကို ထပ်မ run ပါနှင့်။ အဟောင်း workspace ဖြစ်လျှင် `agent/ros2-specialist/template/opencode.json` ကို workspace ရဲ့ `opencode.json` ထဲ ကူးပြီးမှ `ros2agent llama_ros2_test` ကို ဖွင့်ပါ။

Gazebo task တောင်းသည့်အခါ request ထဲတွင် **ROS 2 Humble နှင့် Gazebo Harmonic** နှစ်ခုလုံးကို အတိအကျဖော်ပြပါ။ Build container ထဲမှာ လိုအပ်သော Gazebo/`ros_gz` dependencies ရှိမရှိ `ros2check` နဲ့ စစ်ပါ။

## $\color{red}{\text{၄။ Laptop ပေါ်မှာ ROS 2 စမ်းရန်}}$

Agent ထဲမှာ package တစ်ခုတောင်းပါ။ ပြီးလျှင် ဒီ command တွေကို laptop ပေါ်မှာ run ပါ။

```bash
cd ~/ros2_agent_ws/llama_ros2_test
./tools/ros2check

# <package> နှင့် <executable> ကို ထုတ်ပေးထားသော package အမည်များဖြင့် အစားထိုးပါ။
./tools/ros2exec "ros2 run <package> <executable>"
```

`ros2check` က PASS ဖြစ်ပြီး `ros2exec` ဖြင့် node behavior စစ်ပြီးမှ ပြီးစီးသည်။

References:
- `docs/llama-cpp.md`
- `agent/ros2-specialist/template/opencode.json`
- `agent/ros2-specialist/bin/ros2agent`
- `README.md`
