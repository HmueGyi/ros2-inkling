# $\color{#00c853}{\text{ros2-inkling ကို run ထားသော Hardware}}$

ဒီ repo ကို develop လုပ်ခြင်း၊ model serve လုပ်ခြင်း၊ ROS 2 package များ build/run စစ်ဆေးခြင်းနှင့် benchmark များလုပ်ခြင်းတို့ကို **Dell Pro Max with GB10** တစ်လုံးတည်းပေါ်တွင် လုပ်ထားပါသည်။ ၎င်းတွင် NVIDIA GB10 Grace Blackwell superchip ပါဝင်ပြီး NVIDIA DGX Spark platform ကို အခြေခံထားပါသည်။ (`README.md`)

## $\color{red}{\text{စက်၏ Specification}}$

| အစိတ်အပိုင်း | Specification |
|---|---|
| စက် | Dell Pro Max with GB10 |
| GPU | NVIDIA GB10 (Blackwell); NVFP4 နှင့် MXFP8 ကို support လုပ်သည် |
| Memory | CPU/GPU မျှဝေသုံးသော 128 GB unified memory (အသုံးပြုနိုင်မှု 121 GiB ခန့်) |
| CPU architecture | Arm64 (`aarch64`) |
| Storage | 4 TB NVMe (3.6 TiB ခန့်) |
| OS | Ubuntu 24.04 |
| Container runtime | Docker နှင့် NVIDIA container runtime |

## $\color{red}{\text{Model နှင့် Performance}}$

- `Inkling 2 Mini` ၏ model weights သည် 20 GB ခန့်ရှိပါသည်။
- `vLLM` ဖြင့် request တစ်ခုအတွက် base model သည် 47 tokens/s ခန့်၊ fine-tuned model သည် 55 tokens/s ခန့် ထုတ်ပေးခဲ့ပါသည်။
- တစ်ပြိုင်နက် request 4 ခုအတွက် စုစုပေါင်း 108–130 tokens/s ခန့် ရရှိခဲ့ပါသည်။
- LoRA training ကို `bf16` ဖြင့်လုပ်ရာ 53 GB memory ခန့်လိုပြီး စက်ပေါ်တွင် training လုပ်နိုင်သော်လည်း အပြည့်အစုံ training run ကို Brev ပေါ်ရှိ RTX PRO 6000 GPU ၂ လုံးဖြင့် လုပ်ထားပါသည်။

Model server နှင့် 53 GB training job ကို တစ်ချိန်တည်းလုပ်သောအခါ memory မလုံလောက်၍ စက် restart ဖြစ်ခဲ့ဖူးပါသည်။ ထို့ကြောင့် GPU memory အများကြီးသုံးသော job များကို တစ်ခုချင်း run ရန် README က အကြံပြုထားပါသည်။

## $\color{red}{\text{အရေးကြီးသော ခွဲခြားချက်}}$

အထက်ပါ specification သည် repo ကို စမ်းသပ်တိုင်းတာထားသော စက်၏အချက်အလက်ဖြစ်ပါသည်။ `README.md` ၏ Quick start အရ အလားတူ run ရန် NVIDIA GPU၊ Docker နှင့် NVIDIA container runtime လိုအပ်ပြီး `Inkling 2 Mini` အတွက် 20 GB ခန့်ရှိသော GPU memory လိုပါသည်။ 32 GB နှင့်အထက်ကို အကြံပြုထားပါသည်။

## $\color{red}{\text{ကိုးကားရန်}}$

- `README.md` — Hardware နှင့် Quick start အပိုင်း
- `docs/results.md` — တိုင်းတာထားသော benchmark ရလဒ်များ
- `docs/fine-tuning.md` — LoRA training အတွက် အသုံးပြုခဲ့သော hardware

References:
- `README.md`
- `docs/results.md`
- `docs/fine-tuning.md`
