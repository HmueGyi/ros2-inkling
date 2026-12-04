# $\color{#00c853}{\text{VS Code Chat မှာ Inkling သုံးခြင်း}}$

ဒီ setup မှာ VS Code ရဲ့ built-in Chat ကို Custom Endpoint အဖြစ် `mr_robot` ရှိ `llama.cpp` server နဲ့ချိတ်ပါတယ်။ သီးခြား OpenCode Chat extension မလိုပါ။

## $\color{red}{\text{လိုအပ်ချက်များ}}$

- Laptop မှာ VS Code၊ `code` CLI နဲ့ Docker ရှိရပါမယ်။
- Laptop မှ `192.168.1.34:8081` ကို ချိတ်ဆက်နိုင်ရပါမယ်။
- `mr_robot` မှာ `Inkling 2 Mini` ကို serve လုပ်တဲ့ `llama-server` အလုပ်လုပ်နေရပါမယ်။

## $\color{red}{\text{Setup နဲ့ အသုံးပြုပုံ}}$

Laptop dependency နဲ့ workspace setup အတွက် [`app/README.md`](../app/README.md) ကိုလိုက်နာပါ။ Repo root မှ `./run.sh humble` သို့မဟုတ် `./run.sh jazzy` ကို run လုပ်ပါ။ Script က server ရဲ့ `/v1/models` ကိုစစ်ပြီး သက်ဆိုင်ရာ ROS workspace ကို VS Code ရဲ့ ပုံမှန် profile နဲ့ဖွင့်ပါတယ်။

ပထမဆုံးတစ်ကြိမ်သာ Chat view ရဲ့ **Add Models** → **Custom Endpoint** ကိုရွေးပြီး `Inkling` provider၊ `local` API key နဲ့ **Chat Completions** API type ထည့်ပါ။ ဖွင့်လာတဲ့ `chatLanguageModels.json` ထဲ model ID `inkling-2-mini`၊ endpoint `http://192.168.1.34:8081/v1/chat/completions` နဲ့ `toolCalling: true` ကို သတ်မှတ်ပါ။ Full JSON နမူနာကို repo root [`README.md`](../README.md) မှာကြည့်ပါ။

ပြီးရင် Chat model picker မှ **Inkling 2 Mini** ကိုရွေးပါ။ Model တုံ့ပြန်မှုမရှိလျှင် server အလုပ်လုပ်နေသလား၊ `/v1/models` က `inkling-2-mini` ကိုပြန်ပေးသလား စစ်ပါ။ အခြား Copilot session သို့မဟုတ် model နဲ့ chat ဆက်ရနေခြင်းက llama.cpp ချိတ်ထားကြောင်း မသက်သေပြပါ။

ROS package ကို build/check လုပ်ရာမှာ workspace ရဲ့ `./tools/ros2check` က distro နဲ့ကိုက်တဲ့ Docker image ကိုသုံးပါတယ်။ Agent ဖွင့်ရန် Gazebo Harmonic မလိုပါ။ Simulation package ကိုယ်တိုင် run မယ်ဆို သက်ဆိုင်ရာ Gazebo setup လိုနိုင်ပါတယ်။

References:
- `README.md`
- `app/README.md`
- `app/run.sh`
- `run.sh`
- [VS Code Custom Endpoint docs](https://code.visualstudio.com/docs/agent-customization/model-providers)
