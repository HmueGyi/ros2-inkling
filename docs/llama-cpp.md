# $\color{#00c853}{\text{llama.cpp Backend အသုံးပြုခြင်း}}$

`ros2-inkling` ကို `vLLM` default အတိုင်းသုံးနိုင်သလို OpenAI-compatible API ပေးသော `llama.cpp` server ကိုလည်း backend အဖြစ်ရွေးနိုင်ပါသည်။ ဒီနည်းလမ်းတွင် `ros2-inkling` က model server ကို မစတင်၊ မရပ်တန့်ဘဲ ဖွင့်ပြီးသား server ကိုသာ ချိတ်ဆက်ပါသည်။

## $\color{red}{\text{mr robot ပေါ်တွင် Kit တပ်ဆင်ရန်}}$

Repo checkout ထဲတွင် `rag/corpus.jsonl` မရှိသေးပါက အရင်တည်ဆောက်ပါ။ ပြီးလျှင် kit ကို SSH ဖြင့် `mr_robot` သို့ install လုပ်ပါ-

```bash
make data
make install HOST=mr_robot@192.168.1.34
```

`rag/corpus.jsonl` ရှိပြီးသားဆို `make install HOST=...` ကိုသာ run ပါ။

## $\color{red}{\text{OpenCode Agent ဖြင့် အသုံးပြုရန်}}$

`llama-server` က `mr_robot` ပေါ်တွင် port `8081` ဖြင့် run နေပါက agent ကို ထိုစက်ပေါ်တွင်ဖွင့်ပါ-

```bash
export ROS2GEN_API=http://127.0.0.1:8081/v1
ros2agent new my_robot jazzy
ros2agent my_robot
```

`ros2agent` သည် `/v1/models` မှ model ID ကိုယူပြီး OpenCode ကိုလိုအပ်သော environment variable များနှင့် ဖွင့်ပေးပါသည်။ OpenCode က ထိုတန်ဖိုးများကို `opencode.json` ထဲတွင် အသုံးပြုပါသည်။ Server ID သည် `inkling-2-mini` ဖြစ်လျှင် `local/inkling-2-mini` profile ကို အလိုအလျောက်ရွေးကာ context ကို `294912` ဟု သတ်မှတ်ပါသည်။ လက်ရှိ workspace ၏ config ကို နောက်မှပြင်လိုပါက `~/ros2_agent_ws/my_robot/opencode.json` ကိုဖွင့်ပါ။

Agent ကို အခြားကွန်ပျူတာမှ run မည်ဆို `ROS2GEN_API` ကို server ၏ LAN address ဖြင့် သတ်မှတ်ပါ-

```bash
export ROS2GEN_API=http://mr_robot_IP:8081/v1
```

LAN ပေါ်တွင် server ဖွင့်ထားပါက `llama-server` တွင် `--api-key` သတ်မှတ်ပြီး client ဘက်တွင် `ROS2GEN_API_KEY` ကို သတ်မှတ်ပါ။ တစ်စက်တည်းသုံးလျှင် server ကို `127.0.0.1` သို့ bind လုပ်ခြင်းက ပိုသင့်တော်ပါသည်။

အရင်က ဖန်တီးထားသော workspace တွင် template အသစ်မပါသေးပါက `agent/ros2-specialist/template/opencode.json` ကို ထို workspace ၏ `opencode.json` အဖြစ် ကူးထည့်ပြီး launcher ဖြင့် ပြန်ဖွင့်ပါ။

`opencode.json` သည် model server ၏ tool-call စွမ်းရည်ကို `tools: true` ဟု သတ်မှတ်ထားသည်။ Tool call အလုပ်မလုပ်ပါက `llama.cpp` build ၏ chat template နှင့် tool-call parsing ကို စစ်ပါ။ Server က 288K context သုံးနေသော်လည်း ပိုတိုသော context ဖြင့်စမ်းလိုပါက workspace config ထဲရှိ `limit.context` ကို လျှော့နိုင်ပါသည်။

## $\color{red}{\text{One-Shot Generator ဖြင့် အသုံးပြုရန်}}$

`rag/ros2gen.py` သည် `ROS2GEN_API` နဲ့ `ROS2GEN_MODEL` ကို ဖတ်ပါသည်။ `rag/ros2gen.sh` ကို external backend နဲ့ run သည့်အခါ `ROS2GEN_BACKEND=external` သတ်မှတ်ပါ။ ဒီအခါ script က vLLM container ကို မစတင်ဘဲ ပြင်ပ endpoint ကို စစ်ဆေးအသုံးပြုပါသည်။

```bash
ROS2GEN_BACKEND=external \
ROS2GEN_API=http://127.0.0.1:8081/v1 \
ROS2GEN_MODEL=inkling-2-mini \
./rag/ros2gen.sh jazzy "Create a Python talker and listener on /chatter"
```

## $\color{red}{\text{vLLM နှင့် Claude Code}}$

`ROS2GEN_BACKEND` ကို မသတ်မှတ်လျှင် `vLLM` default သည် မပြောင်းလဲပါ။ `ros2claude` အတွက်လည်း OpenAI-compatible endpoint ကို `ROS2GEN_API` ဖြင့် သတ်မှတ်ပါ။ Server model metadata မှ context ကို မရနိုင်ပါက `ROS2GEN_CONTEXT=294912` ဖြင့် Claude Code context limit ကို သတ်မှတ်နိုင်ပါသည်။

References:
- `agent/ros2-specialist/bin/ros2agent`
- `agent/ros2-specialist/template/opencode.json`
- `agent/ros2-specialist/bin/ros2claude`
- `rag/ros2gen.sh`
- `rag/ros2gen.py`
- [OpenCode custom provider configuration](https://opencode.ai/docs/providers)
- [OpenCode model configuration](https://opencode.ai/docs/models)
