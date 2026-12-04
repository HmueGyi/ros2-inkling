# $\color{#00c853}{\text{VS Code တွင် ROS 2 Agent သုံးခြင်း}}$

`ros2-inkling` workspace ကို VS Code ထဲမှာ OpenCode extension နဲ့သုံးနိုင်ပါတယ်။ `ros2agent vscode` က workspace ကိုဖွင့်ပြီး `ROS2GEN_API`, model ID နဲ့ API key ကို VS Code process ဆီပို့ပေးပါတယ်။ ထို့ကြောင့် workspace တစ်ခုချင်းစီအတွက် `opencode.json` ကို လက်နဲ့ပြင်စရာမလိုပါ။

## $\color{red}{\text{လိုအပ်ချက်များ}}$

- Laptop မှာ VS Code နဲ့ `code` command ရှိရပါမယ်။
- Laptop မှာ `ros2agent` တပ်ဆင်ပြီးသားဖြစ်ရပါမယ်။ Repo ပေါ်က `make install` နဲ့ setup လုပ်ရန် [`To_Learn/todo.md`](../To_Learn/todo.md) ကိုကြည့်ပါ။
- Laptop မှာ OpenCode CLI ထည့်ထားရပါမယ်။ VS Code extension က OpenCode CLI ကို အသုံးပြုပါတယ်။ [Marketplace extension](https://marketplace.visualstudio.com/items?itemName=sst-dev.opencode-v2) ကိုကြည့်ပါ။
- Laptop မှ `mr_robot` ၏ `192.168.1.34:8081` ကို ချိတ်ဆက်နိုင်ပြီး `llama-server` run နေရပါမယ်။
- ROS package ကို build/check လုပ်ဖို့ Laptop မှာ Docker ရှိရပါမယ်။ Humble workspace အတွက် `ros:humble-ros-base` image လိုပါတယ်။

## $\color{red}{\text{တပ်ဆင်ခြင်း}}$

Laptop ပေါ်တွင် OpenCode CLI နှင့် VS Code extension တပ်ဆင်ပါ။ Marketplace မှာ extension ကို Beta ဟု ဖော်ပြထားပါတယ်-

```bash
curl -fsSL https://opencode.ai/install | bash
code --install-extension sst-dev.opencode-v2
```

အရင် install လုပ်ထားသော VS Code instance များကို ပိတ်ပါ။ ပြီးလျှင် laptop terminal အသစ်တွင်-

```bash
export ROS2GEN_API=http://192.168.1.34:8081/v1
ros2agent new my_robot humble
# optional: pull the image before the first build
docker pull ros:humble-ros-base
ros2agent vscode my_robot
```

`ros2agent vscode` သည် server ကို စစ်ပြီး `/v1/models` မှ model ID ကိုရှာကာ OpenCode config အတွက် environment ကို ပြင်ဆင်ပြီး workspace ကို VS Code window အသစ်တွင်ဖွင့်ပါမယ်။ `code` ကို PATH ထဲမတွေ့ပါက `VSCODE=/path/to/code ros2agent vscode my_robot` ကိုသုံးပါ။

VS Code ရှိ OpenCode sidebar ကိုဖွင့်ပြီး agent နဲ့ စကားပြောနိုင်ပါတယ်။ Workspace ထဲတွင် `AGENTS.md`, `skills/` နဲ့ `tools/ros2check` ပါဝင်ပြီး build/check ကို laptop ရဲ့ Docker မှာလုပ်ပါတယ်။ Model inference က `mr_robot` ဆီသို့ network ပေါ်ကနေ သွားပါတယ်။ Gazebo Harmonic ကို တပ်ဆင်ခြင်းဟာ agent ကိုဖွင့်ဖို့ မလိုအပ်ပါ; Gazebo ပါတဲ့ project ကို ကိုယ်တိုင် run စမ်းမယ်ဆိုရင် လိုအပ်နိုင်ပါတယ်။

Workspace template က VS Code အတွက် `Default Dark Modern` theme နဲ့ muted teal, sage, lavender အရောင်များကို ပြင်ဆင်ထားသော `.vscode/settings.json` ကို ထည့်ပေးပါတယ်။ ဒါက workspace setting ဖြစ်လို့ ထို workspace ကိုဖွင့်တဲ့အခါပဲ သက်ရောက်ပါတယ်။ လက်ရှိ workspace ထဲမှာ အသုံးပြုရန် repo ထဲက `agent/ros2-specialist/template/.vscode/settings.json` ကို workspace ရဲ့ `.vscode/settings.json` ထဲ ကူးပါ။

`docker pull ros:humble-ros-base` ကို ကြိုတင်လုပ်ဖို့ မလိုပါ။ `ros2check` က container ကိုစတင်ချိန် Docker က image မရှိသေးလျှင် အလိုအလျောက် download လုပ်ပါမယ်။ ကြိုတင် pull လုပ်ထားခြင်းက ပထမ build အချိန်ကို လျှော့ပေးနိုင်ပါတယ်။

## $\color{red}{\text{အခြားနည်းလမ်းများ}}$

`ros2agent vscode <workspace>` ကို မသုံးဘဲ VS Code ကို တိုက်ရိုက်ဖွင့်လိုပါက VS Code မဖွင့်မီ `ROS2GEN_API`, `ROS2GEN_API_KEY` (လိုအပ်ပါက) နဲ့ model environment variables များကို export လုပ်ပါ။ OpenCode CLI က အဲဒီ environment ကိုရရှိအောင် VS Code အားလုံးကို ပိတ်ပြီး terminal မှ ပြန်ဖွင့်ရပါမယ်။

ဒီညွှန်ကြားချက်သည် VS Code အတွက်ဖြစ်ပါတယ်။ VS Code-based editor တိုင်းတွင် extension marketplace နဲ့ `code` CLI တူညီမည်ဟု မအာမခံနိုင်ပါ။

References:
- `agent/ros2-specialist/bin/ros2agent`
- `agent/ros2-specialist/template/.vscode/extensions.json`
- `agent/ros2-specialist/template/opencode.json`
- `agent/ros2-specialist/toolchain/setup.sh`
- [OpenCode VS Code Extension](https://marketplace.visualstudio.com/items?itemName=sst-dev.opencode-v2)
