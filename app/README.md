# $\color{#00c853}{\text{Laptop မှ VS Code Chat သုံးရန်}}$

ဒီ setup က laptop ပေါ်မှာ ROS 2 workspace ကိုဖွင့်ပြီး VS Code ရဲ့ built-in Chat မှတစ်ဆင့် `mr_robot` ရှိ `llama.cpp` server ကို သုံးစေပါတယ်။ သီးခြား OpenCode VS Code extension, OpenCode CLI, Streamlit, Python virtual environment မလိုပါ။

## $\color{red}{\text{စက်တာဝန်ခွဲခြားပုံ}}$

- `mr_robot` (`192.168.1.34`) — Inkling model နဲ့ `llama-server` ကို run ပါ။
- Laptop — ဒီ repo၊ Docker နဲ့ ROS 2 Humble/Jazzy workspace ကို run ပါ။
- VS Code Chat — **Inkling 2 Mini** Custom Endpoint ကိုရွေးပြီး chat/agent request ပို့ပါ။

## $\color{red}{\text{လိုအပ်သော dependency များ}}$

| Dependency | အသုံးပြုရသည့်နေရာ |
|---|---|
| Ubuntu 22.04 သို့မဟုတ် 24.04 | laptop host |
| Python 3.10+, `python3-tk`, `make`, `git`, `curl` | launcher, repo setup နဲ့ data index |
| Docker Engine နဲ့ Docker access | ROS 2 Humble/Jazzy build/check |
| VS Code desktop app | workspace ကိုဖွင့်ပြီး built-in Chat သုံးရန် |
| LAN ချိတ်ဆက်မှု | `mr_robot:8081` ရှိ `llama-server` ကိုရောက်ရန် |

`app/requirements.txt` ထဲ third-party Python package မရှိပါ။ Humble/Jazzy ကို host မှာ apt ဖြင့်တပ်ရန်မလိုပါ; build/check ကို သက်ဆိုင်ရာ Docker image ထဲမှာလုပ်ပါတယ်။ `app/.install_env.sh` က `make data` လိုပါက ROS reference repositories ကို clone လုပ်နိုင်လို့ disk နေရာ 5.5 GB ခန့်လိုနိုင်ပါတယ်။

## $\color{red}{\text{တစ်ကြိမ်တည်း setup လုပ်ရန်}}$

Repo root မှာ run ပါ။

```bash
cd ~/Desktop/Git/ros2-inkling
app/.install_env.sh both
# သို့မဟုတ် app/.install_env.sh humble
# သို့မဟုတ် app/.install_env.sh jazzy
```

Script က Python/Tkinter, Docker access, ROS images, reference index နဲ့ `ros2-inkling` install ကိုပြင်ဆင်ပါတယ်။ `python3-tk` မရှိလျှင် Ubuntu မှာ `sudo apt install python3-tk` ကို run ပါ။

## $\color{red}{\text{VS Code Chat ထဲ Inkling ချိတ်ဆက်ခြင်း}}$

ဒီအဆင့်ကို ပထမတစ်ကြိမ်သာလုပ်ပါ။ နောက်ပိုင်း Chat model picker မှ **Inkling 2 Mini** ကိုရွေးရုံပါပဲ။

### $\color{cyan}{\text{အဆင့် 1: llama-server ကိုဖွင့်ရန်}}$

`mr_robot` မှာ အောက်ပါအတိုင်း llama-server ကို run ပါ။ `--slot-save-path` က launcher ရဲ့ **Clear context** လုပ်ဆောင်ချက်အတွက်လိုပါတယ်။

```bash
mkdir -p "$HOME/tools/inkling-llama/slots"
cd "$HOME/tools/inkling-llama"
export LD_LIBRARY_PATH="$HOME/tools/inkling-llama/cuda13-libs/nvidia/cu13/lib"

./llama.cpp/llama-server \
  --model "$HOME/models/Inkling-2-Mini-GGUF/Inkling-2-Mini-UD-Q4_K_XL.gguf" \
  --mmproj "$HOME/models/Inkling-2-Mini-GGUF/mmproj-F16.gguf" \
  --ctx-size 131072 \
  --n-predict 2048 \
  --ubatch-size 256 \
  -ctk q4_0 -ctv q4_0 \
  -cmoe --moe-cache-mib auto \
  --parallel 1 \
  --alias inkling-2-mini \
  --host 0.0.0.0 \
  --port 8081 \
  --slot-save-path "$HOME/tools/inkling-llama/slots"
```

Laptop terminal မှ endpoint ကိုစစ်ပါ-

```bash
curl -fsS http://192.168.1.34:8081/v1/models
```

အဖြေထဲမှာ model ID `inkling-2-mini` ပါရပါမယ်။ မရရင် network နဲ့ server ကိုအရင်စစ်ပါ။

### $\color{cyan}{\text{အဆင့် 2: Tkinter launcher မှ workspace ပြင်ဆင်ရန်}}$

Repo root မှာ run ပါ-

```bash
./run.sh humble
# Jazzy အတွက်
./run.sh jazzy
```

Tkinter window ထဲက **Start Humble Workspace** သို့မဟုတ် **Start Jazzy Workspace** ကိုနှိပ်ပါ။ Launcher က server၊ Docker နဲ့ workspace ကိုစစ်/ပြင်ဆင်ပြီး folder path ကိုပြပါမယ်။ **Copy workspace path** ကိုနှိပ်ပြီး သင်အသုံးပြုနေတဲ့ VS Code window မှ **File → Open Folder** ရွေးကာ path ကို paste လုပ်ပါ။ Launcher က VS Code window ကို အလိုအလျောက်မဖွင့်ပါ။

### $\color{cyan}{\text{အဆင့် 3: Custom Endpoint ထည့်ရန်}}$

Workspace ကို VS Code မှာဖွင့်ပြီး **Chat** view ရဲ့ **Add Models** → **Custom Endpoint** ကိုနှိပ်ပါ။ ပြီးရင်-

- Group name: `Inkling`
- API key: `local` — သင့် llama-server command မှာ `--api-key` မပါလို့ placeholder သုံးတာပါ။ Server မှာ key သတ်မှတ်ထားရင် အဲဒီ key ကိုထည့်ပါ။
- API type: **Chat Completions**

### $\color{cyan}{\text{အဆင့် 4: model config ထည့်ရန်}}$

VS Code ဖွင့်ပေးတဲ့ `chatLanguageModels.json` ထဲ `Inkling` provider ကိုထည့်ပါ။ Provider မရှိသေးလျှင် အောက်က full JSON ကိုသုံးပါ။ File ထဲမှာ အခြား provider ရှိလျှင် အဲဒါတွေကိုမဖျက်ဘဲ `Inkling` object ကို အပေါ်ဆုံး array ထဲမှာ comma ခွဲထည့်ပါ။

```json
[
  {
    "name": "Inkling",
    "vendor": "customendpoint",
    "apiKey": "local",
    "apiType": "chat-completions",
    "models": [
      {
        "id": "inkling-2-mini",
        "name": "Inkling 2 Mini",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": true,
        "maxInputTokens": 122880,
        "maxOutputTokens": 2048
      }
    ]
  }
]
```

`local` ကို actual API key သတ်မှတ်ထားပါက အဲဒီ key နဲ့အစားထိုးပါ။ ပြီးလျှင် file ကို save လုပ်ပါ။ Model မပေါ်သေးရင် VS Code ကို **Developer: Reload Window** လုပ်ပါ။

### $\color{cyan}{\text{အဆင့် 5: Chat မှာရွေးပြီးစမ်းရန်}}$

Chat ရဲ့ model picker မှ **Inkling 2 Mini** ကိုရွေးပြီး Chat အသစ်စပါ။ Agent mode မှာ model မပေါ်လျှင် `toolCalling` ကို `true` ထားပြီး BYOK models ကို Agent Host မှာခွင့်ပြုထားကြောင်း စစ်ပါ။ ဥပမာ `ဒီ ROS 2 workspace ရဲ့ distro ကို ros2.json ကနေဖတ်ပြီး ပြောပါ` လို့စမ်းနိုင်ပါတယ်။

အဖြေမလာလျှင် model picker မှာ **Inkling 2 Mini** ရွေးထားသလား၊ `mr_robot` ရဲ့ server run နေသလား ပြန်စစ်ပါ။ အခြား Copilot model နဲ့ chat ဆက်ရနေခြင်းက llama.cpp ချိတ်ထားကြောင်း မသက်သေပြပါ။ ဒီ setup က သီးခြား terminal chat extension မသုံးပါ။

## $\color{red}{\text{Launcher ထဲ token usage ကြည့်ရန်}}$

Launcher ရဲ့ **Context tokens** card က `llama-server` ရဲ့ `/slots` endpoint ကို ၁.၂ စက္ကန့်ခြား poll လုပ်ပြီး လက်ရှိ active request ကို `10K / 200K` (သုံးပြီး / context limit) နဲ့ ကျန်တာ `190K` ပုံစံပြပါတယ်။ အောက်စာကြောင်းမှာ exact token အရေအတွက်ကိုပါပြပါတယ်။ Request ပြီးသွားလျှင် နောက်ဆုံးဖတ်မိထားတဲ့တန်ဖိုးကို ပြပါမယ်။

ဒီကိန်းဂဏန်းတွေက server slot ထဲမှာ လက်ရှိတွက်ထားတဲ့ request context ကိုပြတာပါ။ VS Code ရဲ့ chat history တစ်ခုလုံးအတွက် အမြဲတမ်းတိုးနေတဲ့ token စုစုပေါင်း မဟုတ်ပါ။ Chat အသစ်/အဟောင်းအလိုက် VS Code က server ကိုပို့တဲ့ prompt အရွယ်အစား ပြောင်းနိုင်ပါတယ်။ `/slots` မရတာ၊ သို့မဟုတ် သုံးနေတဲ့ llama.cpp build က prompt token count မပေးတာရှိရင် card မှာ token count unavailable လို့ပြပါမယ်။

**Clear context** က idle server slot ရဲ့ prompt/KV context ကိုရှင်းပြီး used tokens ကို `0` ပြန်ထားပါတယ်။ `--ctx-size 131072` context limit ကို 12 GB VRAM desktop အတွက် သင့်လျော်အောင်ချိန်ထားပါတယ်။ ဒီလုပ်ဆောင်ချက်အတွက် server ကို `--slot-save-path` နဲ့ဖွင့်ထားရပါမယ်။ `--n-predict 2048` က request တစ်ခုရဲ့ generated output ကို 2048 tokens မှာကန့်သတ်ပေးပြီး unlimited generation မဖြစ်အောင် ကာကွယ်ပါတယ်။

Copilot ရဲ့ **Stop** က HTTP stream ကိုပိတ်လိုက်ရင် Chat Completions request ကို cancel လုပ်ဖို့ llama.cpp ကထောက်ပံ့ပါတယ်။ ဒါပေမယ့် `/slots/{id}` မှာ active request ကိုတိုက်ရိုက် cancel လုပ်တဲ့ action မရှိပါ။ **Stop** နှိပ်ပြီးနောက် Launcher မှာ slot က active အဖြစ်ဆက်ပြနေသေးရင် `mr_robot` ရဲ့ server terminal မှာ `Ctrl+C` နှိပ်ပြီး အထက်က command နဲ့ server ကိုပြန်ဖွင့်ပါ; process အသစ်စတဲ့အခါ context usage က `0` ကနေစပါမယ် ([llama.cpp server API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), [VS Code Language Model API](https://code.visualstudio.com/api/references/vscode-api)).

VS Code ရဲ့ chat အဟောင်းကို ဆက်သုံးရင် နောက် request မှာ chat history ကိုပြန်ပို့နိုင်လို့ token ပြန်တက်ပါမယ်; သုညကနေ chat စဖို့ VS Code မှာ **New Chat** ကိုလည်းဖွင့်ပါ။

ROS 2 အလုပ်တောင်းရာမှာ `ROS 2 Humble` သို့မဟုတ် `ROS 2 Jazzy` ကို အတိအကျရေးပါ။ Build/check ကို workspace ထဲက `./tools/ros2check` က laptop Docker ဖြင့်လုပ်ပါတယ်။

## $\color{red}{\text{API endpoint ပြောင်းရန်}}$

Server IP သို့မဟုတ် port မတူပါက-

```bash
ROS2GEN_API=http://192.168.1.34:8081/v1 ./run.sh humble
```

llama-server မှာ `--api-key` သတ်မှတ်ထားလျှင်-

```bash
ROS2GEN_API=http://192.168.1.34:8081/v1 \
ROS2GEN_API_KEY='your-server-key' \
./run.sh humble
```

References:
- `README.md`
- `app/.install_env.sh`
- `app/launcher.py`
- `app/prepare_workspace.sh`
- `app/run.sh`
- `run.sh`
- `agent/ros2-specialist/template/.vscode/settings.json`
