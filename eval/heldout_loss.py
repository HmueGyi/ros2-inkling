"""Held-out loss of the base model and of base + ROS 2 LoRA, on the same 64 examples training used.
Needs the GPU to itself (about 55 GB): stop the vLLM server first.
  python3 heldout_loss.py <model_dir> <adapter_dir> <data_dir> <out.json>
"""
import json, math, os, random, sys, time
import torch
from peft import PeftModel
from transformers import AutoModelForImageTextToText, AutoTokenizer

model_dir, adapter, data, out = sys.argv[1:5]
tok = AutoTokenizer.from_pretrained(model_dir)
rows = []
for n in ("ros2_code_eval.jsonl", "ros2_releases_eval.jsonl"):     # same order and shuffle as train.py
    rows += [json.loads(l) for l in open(os.path.join(data, n))]
random.Random(1).shuffle(rows)
rows = rows[:64]


def render(msgs, gen):
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=gen, reasoning_effort="none")


enc = []
for r in rows:
    p = tok(render(r["messages"][:-1], True), add_special_tokens=False)["input_ids"]
    f = tok(render(r["messages"], False), add_special_tokens=False)["input_ids"][:4096]
    enc.append((torch.tensor(f), torch.tensor([-100] * len(p) + f[len(p):]), r.get("kind", "release")))

model = AutoModelForImageTextToText.from_pretrained(model_dir, dtype=torch.bfloat16, device_map="cuda")
model = PeftModel.from_pretrained(model, adapter)
model.eval()


@torch.no_grad()
def loss(tag):
    per = {}; tot = n = 0; t = time.time()
    for ids, lab, kind in enc:
        o = model(input_ids=ids[None].cuda(), labels=lab[None].cuda())
        k = int((lab != -100).sum()); tot += o.loss.item() * k; n += k
        a = per.setdefault(kind, [0.0, 0]); a[0] += o.loss.item() * k; a[1] += k
    r = {"loss": tot / n, "perplexity": math.exp(tot / n), "by_kind": {k: v[0] / v[1] for k, v in per.items()},
         "seconds": round(time.time() - t)}
    print(tag, json.dumps(r), flush=True)
    return r


with model.disable_adapter():
    base = loss("base")
tuned = loss("tuned")
json.dump({"examples": len(enc), "base": base, "tuned": tuned}, open(out, "w"), indent=1)
