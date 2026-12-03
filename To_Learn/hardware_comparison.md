# $\color{#00c853}{\text{mr robot စက်နှင့် GB10 စက် Hardware နှိုင်းယှဉ်ချက်}}$

`mr_robot` စက်သို့ SSH ဖြင့် read-only command များ run လုပ်ပြီး hardware ကို စစ်ဆေးထားပါသည်။ RAM, VRAM နှင့် disk အရွယ်အစားများသည် OS မှဖော်ပြသော usable capacity အပေါ် အခြေခံသည်။

## $\color{red}{\text{Specification နှိုင်းယှဉ်ချက်}}$

| အစိတ်အပိုင်း | `mr_robot` စက် | Repo စမ်းသပ်ထားသော GB10 စက် |
|---|---|---|
| CPU | Intel Core i7-11700, 8 cores / 16 threads, 2.50 GHz base | NVIDIA GB10 Grace Blackwell platform; README တွင် CPU model အသေးစိတ်မဖော်ပြထား |
| GPU | NVIDIA GeForce RTX 3060, 12 GB dedicated VRAM | NVIDIA GB10 Blackwell GPU |
| System RAM | 64 GB installed ခန့် (Linux မှ 62.6 GiB ခန့်မြင်ရ) | CPU/GPU မျှဝေသုံးသော 128 GB unified memory (အသုံးပြုနိုင်မှု 121 GiB ခန့်) |
| Swap | 46 GiB ခန့် | README တွင် မဖော်ပြထား |
| Storage | 477 GB Intel NVMe + 954 GB SPCC M.2 SSD; root filesystem တွင် 131 GB လွတ် | 4 TB NVMe (3.6 TiB ခန့်) |
| OS | Ubuntu 22.04.5 LTS | Ubuntu 24.04 |
| Architecture | x86_64 | Arm64 (`aarch64`) |

RTX 3060 တွင် စစ်ဆေးသည့်အချိန်၌ 12 GB VRAM ထဲမှ 1 GB ခန့်သာ လွတ်နေပါသည်။ GPU အသုံးပြုမှုအလိုက် ဒီ free VRAM ပမာဏ ပြောင်းလဲနိုင်ပါသည်။

## $\color{red}{\text{128 GB Unified Memory လုပ်နိုင်မလား}}$

ဒီ `mr_robot` စက်ကို software setting သို့မဟုတ် RAM ထပ်တပ်ခြင်းဖြင့် GB10 ကဲ့သို့ **128 GB unified CPU/GPU memory** ဖြစ်အောင် မလုပ်နိုင်ပါ။ ၎င်းတွင် CPU ၏ system RAM နှင့် RTX 3060 ၏ 12 GB VRAM သည် သီးခြား hardware memory ဖြစ်သည်။ Motherboard က 128 GB system RAM ကို support လုပ်နိုင်မနိုင်ကိုတော့ စစ်ဆေးထားသော အချက်အလက်များဖြင့် မဆုံးဖြတ်နိုင်ပါ။ RAM ကို 128 GB အထိတိုးနိုင်ခဲ့ရင်တောင် RTX 3060 VRAM သည် 12 GB ပဲဖြစ်ပြီး unified memory မဖြစ်ပါ။

GPU က system RAM ကို အချို့နည်းလမ်းများဖြင့် အသုံးပြုနိုင်တာရှိသော်လည်း အဲဒီပုံစံသည် GB10 ၏ CPU/GPU တစ်ပြိုင်နက်မျှဝေသုံးသော physical unified memory နဲ့ မတူပါ။ Model အလုပ်လုပ်ပုံအပေါ်မူတည်ပြီး system RAM သို့ offload လုပ်လျှင် အလုပ်လုပ်နိုင်သော်လည်း GPU VRAM ထဲတစ်ခုလုံးတင်သည့်ပုံစံထက် နှေးနိုင်ပါသည်။

## $\color{red}{\text{Inkling 2 Mini အတွက် သက်ရောက်မှု}}$

Repo တွင် `Inkling 2 Mini` weights သည် 20 GB ခန့်ဟု ဖော်ပြထားပြီး `mr_robot` ၏ GPU VRAM သည် 12 GB ဖြစ်သည်။ ထို့ကြောင့် weights ကို VRAM ထဲတစ်ခုလုံး တင်နိုင်မည်မဟုတ်ပါ။ Quantization သို့မဟုတ် CPU/RAM offload ဖြင့် စမ်းနိုင်သော်လည်း သက်ဆိုင်ရာ model format နှင့် `vLLM` configuration က ခွင့်ပြုမပြုကို သီးခြားစမ်းသပ်ရပါမည်။ အခု hardware စစ်ဆေးမှုအတွင်း model ကို မ run ထားပါ။

## $\color{red}{\text{ကိုးကားရန်}}$

- `README.md` — GB10 စက်၏ specification နှင့် model weights အရွယ်အစား
- `docs/results.md` — GB10 ပေါ်ရှိ benchmark အခြေအနေ
- SSH ဖြင့် စစ်ဆေးမှု — `lscpu`, `free -h`, `lsblk`, `df -hT`, `nvidia-smi`, `/etc/os-release`

References:
- `README.md`
- `docs/results.md`
