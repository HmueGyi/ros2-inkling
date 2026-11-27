"""LoRA fine-tune Inkling-2-Mini into a ROS 2 package/node specialist. Single or multi GPU.

Launch through run.sh (uses `accelerate launch`, one process per GPU; each loads its own bf16 copy, ~53 GB).
All settings are environment variables, see the CONFIG block. Outputs go to $OUT:
  train.log          progress lines (step, loss, tokens/s, ETA, cost so far)
  checkpoint/        latest LoRA adapter + state.json (resume with RESUME=1)
  lora_adapter/      final adapter
  summary.json       timings, eval losses
  samples.json       a few generated answers from the tuned model
"""
import json, math, os, random, time
import torch
from accelerate import Accelerator
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForImageTextToText, AutoTokenizer

# ---------------- CONFIG ----------------
E = os.environ.get
MODEL = E("MODEL", "/ft/model")
DATA = E("DATA", "/ft/data")
OUT = E("OUT", "/ft/out")
TRAIN_FILES = E("TRAIN_FILES", "ros2_code_train.jsonl,ros2_releases_train.jsonl").split(",")
EVAL_FILES = E("EVAL_FILES", "ros2_code_eval.jsonl,ros2_releases_eval.jsonl").split(",")
EPOCHS = float(E("EPOCHS", 1))
LR = float(E("LR", 1e-4))
LORA_R = int(E("LORA_R", 32))
GRAD_ACC = int(E("GRAD_ACC", 8))          # examples per optimizer step, per GPU
MAX_TOKENS = int(E("MAX_TOKENS", 8192))   # longer examples are truncated (longest in the data is ~7,900)
MAX_STEPS = int(E("MAX_STEPS", 0))        # >0: stop early (smoke test)
MAX_HOURS = float(E("MAX_HOURS", 0))      # >0: hard stop for the training loop, adapter is saved
COST_PER_HOUR = float(E("COST_PER_HOUR", 0))
SAVE_EVERY = int(E("SAVE_EVERY", 50))     # optimizer steps
EVAL_EVERY = int(E("EVAL_EVERY", 0))      # optimizer steps, 0 = only start/end
EVAL_N = int(E("EVAL_N", 64))
BASE_EVAL = E("BASE_EVAL", "1") == "1"
GRAD_CKPT = E("GRAD_CKPT", "1") == "1"
RESUME = E("RESUME", "0") == "1"
N_SAMPLES = int(E("N_SAMPLES", 6))
EFFORT = "none"                           # answers in the dataset have no reasoning trace
TARGETS = r".*language_model\.layers\.\d+\.self_attn\.((q_proj|k_proj|v_proj)\.linear|o_proj\.(linear|gate_proj))"
# ----------------------------------------

acc = Accelerator()
main = acc.is_main_process
os.makedirs(OUT, exist_ok=True)
T0 = time.time()


def log(*a):
    if main:
        line = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
        print(line, flush=True)
        open(f"{OUT}/train.log", "a").write(line + "\n")


def load(names):
    rows = []
    for n in names:
        p = os.path.join(DATA, n.strip())
        if os.path.exists(p):
            rows += [json.loads(l) for l in open(p)]
        else:
            log("WARNING: missing", p)
    return rows


tok = AutoTokenizer.from_pretrained(MODEL)


def render(msgs, gen):
    return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=gen, reasoning_effort=EFFORT)


def encode(row):
    msgs = row["messages"]
    prompt, full = render(msgs[:-1], True), render(msgs, False)
    assert full.startswith(prompt)
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    f = tok(full, add_special_tokens=False)["input_ids"][:MAX_TOKENS]
    if len(f) <= len(p) + 8:                 # prompt alone fills the window
        return None
    return torch.tensor(f), torch.tensor([-100] * len(p) + f[len(p):])


random.seed(0)
torch.manual_seed(0)
train_rows, eval_rows = load(TRAIN_FILES), load(EVAL_FILES)
random.Random(1).shuffle(eval_rows)
train = [x for x in (encode(r) for r in train_rows) if x]
evalset = [x for x in (encode(r) for r in eval_rows[:EVAL_N]) if x]
n_tok = sum(len(i) for i, _ in train)
log(f"gpus={acc.num_processes} train={len(train)} ({n_tok/1e6:.2f}M tokens/epoch) eval={len(evalset)} "
    f"epochs={EPOCHS} lr={LR} r={LORA_R} grad_acc={GRAD_ACC}")

t = time.time()
model = AutoModelForImageTextToText.from_pretrained(MODEL, dtype=torch.bfloat16, device_map={"": acc.device})
log(f"model loaded in {time.time()-t:.0f}s on {acc.device}; {torch.cuda.memory_allocated(acc.device)/1e9:.1f} GB")

ckpt = f"{OUT}/checkpoint"
state = {"step": 0, "seen": 0}
if RESUME and os.path.exists(f"{ckpt}/state.json"):
    model = PeftModel.from_pretrained(model, ckpt, is_trainable=True)
    state = json.load(open(f"{ckpt}/state.json"))
    log(f"resumed from step {state['step']} ({state['seen']} examples seen)")
else:
    model = get_peft_model(model, LoraConfig(r=LORA_R, lora_alpha=2 * LORA_R, lora_dropout=0.05, target_modules=TARGETS))
if main:
    model.print_trainable_parameters()
if GRAD_CKPT:
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()

params = [p for p in model.parameters() if p.requires_grad]
opt = torch.optim.AdamW(params, lr=LR, weight_decay=0.0)

# each GPU takes every num_processes-th example of a shared shuffled order
order = []
for ep in range(math.ceil(EPOCHS)):
    idx = list(range(len(train)))
    random.Random(100 + ep).shuffle(idx)
    order += idx
order = order[: int(len(train) * EPOCHS)]
world, rank = acc.num_processes, acc.process_index
per_step = GRAD_ACC * world
steps_total = math.ceil(len(order) / per_step)
if MAX_STEPS:
    steps_total = min(steps_total, MAX_STEPS)
warm = max(1, min(30, steps_total // 10))
sched = torch.optim.lr_scheduler.LambdaLR(
    opt, lambda s: min(1.0, (s + 1) / warm) * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * min(s, steps_total) / steps_total))))
for _ in range(state["step"]):
    sched.step()


def unwrap():
    return acc.unwrap_model(model)


@torch.no_grad()
def eval_loss(tag):
    if not main or not evalset:
        return None
    m = unwrap(); m.eval(); t = time.time(); tot = n = 0
    for ids, lab in evalset:
        out = m(input_ids=ids[None].to(acc.device), labels=lab[None].to(acc.device))
        k = int((lab != -100).sum()); tot += out.loss.item() * k; n += k
    m.train()
    l = tot / max(n, 1)
    log(f"EVAL {tag}: loss {l:.4f} (perplexity {math.exp(l):.2f}) on {len(evalset)} held-out examples, {time.time()-t:.0f}s")
    return l


def save(path, step, seen):
    if main:
        unwrap().save_pretrained(path)
        json.dump({"step": step, "seen": seen}, open(f"{path}/state.json", "w"))


def sync_grads():
    """Average LoRA gradients across GPUs (manual all-reduce; the frozen base model is never synchronised)."""
    if world == 1:
        return
    flat = torch.cat([(p.grad if p.grad is not None else torch.zeros_like(p)).flatten().float() for p in params])
    torch.distributed.all_reduce(flat, op=torch.distributed.ReduceOp.SUM)
    flat /= world
    o = 0
    for p in params:
        k = p.numel(); p.grad = flat[o:o + k].view_as(p).to(p.dtype); o += k


summary = {"gpus": world, "train_examples": len(train), "tokens_per_epoch": n_tok, "epochs": EPOCHS}
summary["eval_loss_base"] = eval_loss("base") if (BASE_EVAL and state["step"] == 0) else None
acc.wait_for_everyone()

model.train()
step, seen = state["step"], state["seen"]
t_train = time.time(); tok_done = 0; run = 0.0; run_n = 0; stopped = ""
while step < steps_total:
    chunk = order[seen: seen + per_step]
    if not chunk:
        break
    mine = chunk[rank::world]
    for i in mine:
        ids, lab = train[i]
        out = model(input_ids=ids[None].to(acc.device), labels=lab[None].to(acc.device))
        (out.loss / max(len(mine), 1)).backward()
        run += out.loss.item(); run_n += 1
    sync_grads()
    torch.nn.utils.clip_grad_norm_(params, 1.0)
    opt.step(); sched.step(); opt.zero_grad(set_to_none=True)
    step += 1; seen += len(chunk); tok_done += sum(len(train[i][0]) for i in chunk)
    el = time.time() - t_train
    if main and (step % 5 == 0 or step <= 3):
        tps = tok_done / el
        left = sum(len(train[i][0]) for i in order[seen: steps_total * per_step])
        eta_h = left / tps / 3600
        total_h = (time.time() - T0) / 3600
        cost = f" cost so far ${total_h*COST_PER_HOUR:.2f}, to finish ~${(total_h+eta_h)*COST_PER_HOUR:.2f}" if COST_PER_HOUR else ""
        log(f"step {step}/{steps_total} loss {run/run_n:.4f} lr {sched.get_last_lr()[0]:.2e} {tps:.0f} tok/s "
            f"elapsed {el/60:.1f}m eta {eta_h*60:.0f}m{cost}")
        run = 0.0; run_n = 0
    if step % SAVE_EVERY == 0:
        save(ckpt, step, seen)
    if EVAL_EVERY and step % EVAL_EVERY == 0:
        eval_loss(f"step{step}")
    if MAX_HOURS and el / 3600 > MAX_HOURS:
        stopped = f"time budget of {MAX_HOURS}h reached"
        break

acc.wait_for_everyone()
summary.update(train_seconds=time.time() - t_train, steps=step, steps_planned=steps_total,
               tokens_per_second=tok_done / max(time.time() - t_train, 1), stopped_early=stopped)
log(f"training finished: {step}/{steps_total} steps in {(time.time()-t_train)/60:.1f} min" + (f" ({stopped})" if stopped else ""))
save(ckpt, step, seen)
save(f"{OUT}/lora_adapter", step, seen)
if main:
    tok.save_pretrained(f"{OUT}/lora_adapter")
summary["eval_loss_tuned"] = eval_loss("tuned")

if main and N_SAMPLES:
    m = unwrap(); m.eval(); samples = []
    picks = [r for r in eval_rows if r.get("kind") in ("package", "file", "doc")][:N_SAMPLES] or eval_rows[:N_SAMPLES]
    for r in picks:
        prompt = render(r["messages"][:-1], True) + "<|message_model|><|content_text|>"
        ids = tok(prompt, add_special_tokens=False, return_tensors="pt").input_ids.to(acc.device)
        with torch.no_grad():
            o = m.generate(ids, max_new_tokens=500, do_sample=False, eos_token_id=[200006, 200010])
        samples.append({"question": r["messages"][1]["content"], "reference": r["messages"][-1]["content"],
                        "generated": tok.decode(o[0, ids.shape[1]:], skip_special_tokens=True)})
        log(f"sample {len(samples)}/{len(picks)} generated")
    json.dump(samples, open(f"{OUT}/samples.json", "w"), indent=1, ensure_ascii=False)

if main:
    summary["total_hours"] = (time.time() - T0) / 3600
    if COST_PER_HOUR:
        summary["cost_usd"] = summary["total_hours"] * COST_PER_HOUR
    json.dump(summary, open(f"{OUT}/summary.json", "w"), indent=1)
    log("DONE", json.dumps(summary))
