"""LoRA fine-tune Inkling-2-Mini on the ROS 2 releases Q&A datasets.

Run inside the vllm/vllm-openai:nightly image (transformers 5.24 with Inkling support) + peft.
Loads the NVFP4/MXFP8 checkpoint; transformers dequantizes the experts to bf16 on load.
Trains LoRA on the attention projections; experts and router stay frozen.
Evaluates base vs tuned on the held-out split with a key-fact match score.
"""
import json, math, os, random, re, sys, time
import torch
from transformers import AutoModelForImageTextToText, AutoTokenizer
from peft import LoraConfig, get_peft_model

MODEL = os.environ.get("MODEL", "thinkingmachines/Inkling-2-Mini")
DATA = os.environ.get("DATA", "/data")
OUT = os.environ.get("OUT", "/out")
EPOCHS = int(os.environ.get("EPOCHS", 3))
LR = float(os.environ.get("LR", 1e-4))
GRAD_ACC = int(os.environ.get("GRAD_ACC", 8))
MAX_EVAL = int(os.environ.get("MAX_EVAL", 1000))
EFFORT = "none"  # dataset answers have no reasoning trace
torch.manual_seed(0); random.seed(0)

def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)

def load(names):
    rows = []
    for n in names:
        rows += [json.loads(l) for l in open(os.path.join(DATA, n))]
    return rows

train_rows = load(["train.jsonl", "github_train.jsonl"])
eval_rows = load(["eval.jsonl", "github_eval.jsonl"])[:MAX_EVAL]
log(f"train={len(train_rows)} eval={len(eval_rows)}")

t0 = time.time()
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=torch.bfloat16, device_map="cuda")
log(f"model loaded in {time.time()-t0:.0f}s; GPU mem {torch.cuda.memory_allocated()/1e9:.1f} GB")
T_LOAD = time.time() - t0

def render(msgs, gen_prompt):
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=gen_prompt, reasoning_effort=EFFORT)

def encode(row):
    msgs = row["messages"]
    prompt = render(msgs[:-1], True)
    full = render(msgs, False)
    assert full.startswith(prompt), "chat template prefix mismatch"
    p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    f_ids = tok(full, add_special_tokens=False)["input_ids"]
    labels = [-100] * len(p_ids) + f_ids[len(p_ids):]
    return torch.tensor(f_ids), torch.tensor(labels)

# --- eval: key facts = dates, backticked tags, numbers ---
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
def facts(text):
    f = set(re.findall(rf"(?:{MONTHS}) \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}", text))
    f = {re.sub(r"(st|nd|rd|th)(?=,? \d{4})", "", x).replace(",", "") for x in f}
    f |= set(re.findall(r"`([^`]+)`", text))
    f |= set(re.findall(rf"(?:{MONTHS}) \d{{4}}", text))
    return f

def norm(t):
    return re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", t).replace(",", "")

@torch.no_grad()
def evaluate(tag):
    model.eval(); t = time.time(); hits = tot = exact = 0; samples = []
    for row in eval_rows:
        # force a direct text answer (no thinking block), same for base and tuned
        prompt = render(row["messages"][:-1], True) + "<|message_model|><|content_text|>"
        ids = tok(prompt, add_special_tokens=False, return_tensors="pt").input_ids.cuda()
        out = model.generate(ids, max_new_tokens=96, do_sample=False, eos_token_id=[200006, 200010])
        gen = tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True)
        ref = row["messages"][-1]["content"]
        fs = facts(ref); g = norm(gen)
        h = sum(1 for x in fs if norm(x) in g)
        hits += h; tot += len(fs); exact += (h == len(fs) and len(fs) > 0)
        samples.append({"q": row["messages"][1]["content"], "ref": ref, "gen": gen, "facts": len(fs), "hit": h})
    n_fact_rows = sum(1 for s in samples if s["facts"])
    res = {"tag": tag, "fact_recall": hits / max(tot, 1), "all_facts_correct": exact / max(n_fact_rows, 1),
           "n": len(eval_rows), "seconds": time.time() - t}
    json.dump({"summary": res, "samples": samples}, open(f"{OUT}/eval_{tag}.json", "w"), indent=1)
    log(f"EVAL {tag}: fact recall {res['fact_recall']:.1%}, all facts correct {res['all_facts_correct']:.1%} ({res['seconds']:.0f}s)")
    return res

# sanity: one generation before anything else
base = evaluate("base")

# --- LoRA ---
targets = r".*language_model\.layers\.\d+\.self_attn\.((q_proj|k_proj|v_proj)\.linear|o_proj\.(linear|gate_proj))"
cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules=targets)
model = get_peft_model(model, cfg)
model.print_trainable_parameters()
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
model.enable_input_require_grads()

data = [encode(r) for r in train_rows]
n_tok = sum(len(x) for x, _ in data)
log(f"train tokens/epoch: {n_tok}")
params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=LR, weight_decay=0.0)
steps_total = math.ceil(len(data) / GRAD_ACC) * EPOCHS
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / 10) * 0.5 * (1 + math.cos(math.pi * s / steps_total)))

t_train = time.time(); step = 0
model.train()
for ep in range(EPOCHS):
    random.shuffle(data); run = 0.0
    for i, (ids, lab) in enumerate(data):
        out = model(input_ids=ids[None].cuda(), labels=lab[None].cuda())
        (out.loss / GRAD_ACC).backward(); run += out.loss.item()
        if (i + 1) % GRAD_ACC == 0 or i == len(data) - 1:
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step(); sched.step(); opt.zero_grad(set_to_none=True); step += 1
            if step % 5 == 0 or step == 1:
                el = time.time() - t_train
                log(f"epoch {ep+1} step {step}/{steps_total} loss {run/(i+1):.4f} "
                    f"elapsed {el/60:.1f}m eta {el/step*(steps_total-step)/60:.1f}m")
    log(f"epoch {ep+1} done, mean loss {run/len(data):.4f}")
T_TRAIN = time.time() - t_train
model.save_pretrained(f"{OUT}/lora_adapter")
tok.save_pretrained(f"{OUT}/lora_adapter")
log(f"adapter saved; training took {T_TRAIN/60:.1f} min")

tuned = evaluate("tuned")
json.dump({"load_s": T_LOAD, "train_s": T_TRAIN, "base": base, "tuned": tuned, "epochs": EPOCHS,
           "train_examples": len(train_rows), "tokens_per_epoch": n_tok}, open(f"{OUT}/summary.json", "w"), indent=1)
log("DONE")
