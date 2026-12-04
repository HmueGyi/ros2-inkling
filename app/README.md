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
  --reasoning-effort low \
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
      },
      {
        "id": "qwen3vl-4b-instruct",
        "name": "Qwen3 VL 4B Instruct",
        "url": "http://192.168.1.34:8081/v1/chat/completions",
        "toolCalling": true,
        "vision": true,
        "maxInputTokens": 401408,
        "maxOutputTokens": 8192
      }
    ]
  }
]
```

`local` ကို actual API key သတ်မှတ်ထားပါက အဲဒီ key နဲ့အစားထိုးပါ။ ပြီးလျှင် file ကို save လုပ်ပါ။ အရင်က ထည့်ထားတဲ့ model ရှိပြီး model picker မှာ `295K` ပြနေသေးလျှင် အဟောင်း entry ကို `maxInputTokens: 122880`၊ `maxOutputTokens: 2048` ဖြင့် update လုပ်ပြီး VS Code မှာ **Developer: Reload Window** လုပ်ပါ။

### $\color{cyan}{\text{အဆင့် 5: Chat မှာရွေးပြီးစမ်းရန်}}$

Server GUI မှာ လက်ရှိ run လုပ်ထားတဲ့ model နဲ့ ကိုက်ညီတဲ့ entry ကို Chat model picker မှရွေးပြီး Chat အသစ်စပါ။ Qwen3-VL-4B ကိုသုံးရန် setup guide အတိုင်း model GGUF နဲ့ `mmproj` ကို download လုပ်၊ folder တူထဲထားပြီး GUI မှာ model ရွေးကာ server ကို start လုပ်ပါ။ GUI က alias `qwen3vl-4b-instruct` နဲ့ `400K` context သတ်မှတ်ပေးပြီး native `256K` ကျော်သည့်အပိုင်းအတွက် YaRN extension သုံးသည်။ Qwen အတွက် `8192` output budget ချန်ထားရန် VS Code config ကို `401408` input tokens သတ်မှတ်ထားပါတယ်—ဖိုင်ပြင် tool payload အရှည်ကိုဖြတ်မသွားစေရန်။ `400K` ကို ဒီစက်ပေါ်မှာ live benchmark မလုပ်ရသေးပါ; memory မလုံလောက်လျှင် context ကို `256K` သို့လျှော့ပါ။ GUI နဲ့ `chatLanguageModels.json` နှစ်ခုစလုံးမှာ context/output limit ကိုက်ညီစေပါ။ Server တစ်ခုတည်းမှာ တစ်ကြိမ်လျှင် model တစ်ခုသာ loaded ဖြစ်နိုင်ပါတယ်။

ရိုးရိုးမေးခွန်း/နှုတ်ဆက်တာအတွက် **Ask** mode သုံးပါ; **Agent** mode က tools နဲ့ system instructions အများကြီးကို prompt ထဲထည့်လို့ စာတိုတစ်ကြောင်းအတွက်တောင် prompt prefill ကြာနိုင်ပါတယ်။ Coding task အတွက်တော့ **Agent** mode သုံးပါ။ Inkling ကိုသုံးလျှင် model ရဲ့ thinking effort ကို ရနိုင်ပါက **Low** ရွေးပါ။ Agent mode မှာ model မပေါ်လျှင် `toolCalling` ကို `true` ထားပြီး BYOK models ကို Agent Host မှာခွင့်ပြုထားကြောင်း စစ်ပါ။ ဥပမာ `ဒီ ROS 2 workspace ရဲ့ distro ကို ros2.json ကနေဖတ်ပြီး ပြောပါ` လို့စမ်းနိုင်ပါတယ်။

အဖြေမလာလျှင် Chat model picker ရွေးချယ်မှုက server GUI မှာ run နေသော model နဲ့ကိုက်ညီသလား၊ `mr_robot` ရဲ့ server run နေသလား ပြန်စစ်ပါ။ အခြား Copilot model နဲ့ chat ဆက်ရနေခြင်းက llama.cpp ချိတ်ထားကြောင်း မသက်သေပြပါ။ ဒီ setup က သီးခြား terminal chat extension မသုံးပါ။

## $\color{red}{\text{Launcher ထဲ token usage ကြည့်ရန်}}$

Launcher ရဲ့ **Context tokens** card က `llama-server` ရဲ့ `/slots` endpoint ကို ၁.၂ စက္ကန့်ခြား poll လုပ်ပြီး လက်ရှိ active request ကို `10K / 128K` (prompt + generated / context limit) နဲ့ ကျန်တာ `118K` ပုံစံပြပါတယ်။ အောက်စာကြောင်းမှာ prompt နဲ့ generated token အရေအတွက်ကို သီးခြားပြပါတယ်။ Prompt အရေအတွက်တက်နေပြီး generated `0` ဖြစ်နေရင် model က prompt ကိုအရင်ဖတ်တွက်နေဆဲဖြစ်ပြီး output token မထုတ်သေးတာပါ။ Request ပြီးသွားလျှင် နောက်ဆုံးဖတ်မိထားတဲ့တန်ဖိုးကို ပြပါမယ်။

ဒီကိန်းဂဏန်းတွေက server slot ထဲမှာ လက်ရှိတွက်ထားတဲ့ request context ကိုပြတာပါ။ VS Code ရဲ့ chat history တစ်ခုလုံးအတွက် အမြဲတမ်းတိုးနေတဲ့ token စုစုပေါင်း မဟုတ်ပါ။ Chat အသစ်/အဟောင်းအလိုက် VS Code က server ကိုပို့တဲ့ prompt အရွယ်အစား ပြောင်းနိုင်ပါတယ်။ `/slots` မရတာ၊ သို့မဟုတ် သုံးနေတဲ့ llama.cpp build က prompt token count မပေးတာရှိရင် card မှာ token count unavailable လို့ပြပါမယ်။

**Clear context** က idle server slot ရဲ့ prompt/KV context ကိုရှင်းပြီး used tokens ကို `0` ပြန်ထားပါတယ်။ Inkling အတွက် `--ctx-size 131072` နဲ့ `--n-predict 2048` သုံးသည်။ Qwen3-VL အတွက် GUI က `400K` context နဲ့ `8192` output limit သုံးပြီး README edit ကဲ့သို့ ရှည်သော file-tool payload ဖြတ်တောက်နိုင်ခြေကို လျှော့ထားပါတယ်။ ဒီလုပ်ဆောင်ချက်အတွက် server ကို `--slot-save-path` နဲ့ဖွင့်ထားရပါမယ်။

Copilot ရဲ့ **Stop** က HTTP stream ကိုပိတ်လိုက်လျှင် llama.cpp က request ကို cancel လုပ်နိုင်သည်။ Stop ပြီး Launcher slot က active хэвээр байвал server-side inference မပြီးသေးတာဖြစ်ပြီး **Clear context** က active slot ရှိချိန်မှာ မလုပ်ပါ။ Server ကိုပိတ်စရာမလိုဘဲ slot idle ဖြစ်တာစောင့်ပြီးမှ clear လုပ်ပါ ([llama.cpp server API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), [VS Code Language Model API](https://code.visualstudio.com/api/references/vscode-api)).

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
