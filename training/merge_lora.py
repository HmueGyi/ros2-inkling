"""Merge the ROS 2 LoRA adapter into Inkling-2-Mini's bf16 attention weights.

Only the 120 targeted attention matrices change (W += alpha/r * B @ A, computed in fp32). Every other
tensor, including the NVFP4/MXFP8 experts and their scales, is copied unchanged, so the merged
checkpoint loads in vLLM exactly like the original.
  python3 merge_lora.py <base_model_dir> <adapter_dir> <out_dir>
"""
import json, os, re, shutil, sys
import torch
from safetensors import safe_open
from safetensors.torch import save_file

base, adapter, out = sys.argv[1:4]
cfg = json.load(open(os.path.join(adapter, "adapter_config.json")))
scale = cfg["lora_alpha"] / cfg["r"]
HF2CKPT = {"q_proj.linear": "wq_du", "k_proj.linear": "wk_dv", "v_proj.linear": "wv_dv",
           "o_proj.linear": "wo_ud", "o_proj.gate_proj": "gate_attn"}

lora = {}
with safe_open(os.path.join(adapter, "adapter_model.safetensors"), "pt") as f:
    for k in f.keys():
        m = re.search(r"language_model\.layers\.(\d+)\.self_attn\.(.+)\.lora_([AB])\.weight$", k)
        assert m and m.group(2) in HF2CKPT, f"unexpected adapter tensor {k}"
        target = f"model.llm.layers.{m.group(1)}.attn.{HF2CKPT[m.group(2)]}.weight"
        lora.setdefault(target, {})[m.group(3)] = f.get_tensor(k)
assert len(lora) == 120 and all(len(v) == 2 for v in lora.values()), len(lora)

os.makedirs(out, exist_ok=True)
for name in os.listdir(base):                     # everything but the main weights: hard links, no extra disk
    s, d = os.path.join(base, name), os.path.join(out, name)
    if name == "model-00001-of-00001.safetensors" or os.path.lexists(d):
        continue
    shutil.copytree(s, d) if os.path.isdir(s) else os.link(s, d)

tensors, rel = {}, []
with safe_open(os.path.join(base, "model-00001-of-00001.safetensors"), "pt") as f:
    meta = f.metadata()
    for k in f.keys():
        t = f.get_tensor(k)
        if k in lora:
            A, B = lora[k]["A"].float(), lora[k]["B"].float()
            assert t.dtype == torch.bfloat16 and tuple(t.shape) == (B.shape[0], A.shape[1]), (k, t.dtype, t.shape)
            delta = scale * (B @ A)
            rel.append((delta.norm() / t.float().norm()).item())
            t = (t.float() + delta).to(torch.bfloat16)
        tensors[k] = t
missing = set(lora) - set(tensors)
assert not missing, f"targets not in checkpoint: {sorted(missing)[:3]}"
save_file(tensors, os.path.join(out, "model-00001-of-00001.safetensors"), metadata=meta)
json.dump({"adapter": os.path.abspath(adapter), "scale": scale, "tensors_changed": len(rel),
           "relative_change_mean": sum(rel) / len(rel), "relative_change_max": max(rel)},
          open(os.path.join(out, "MERGED_FROM.json"), "w"), indent=1)
print(f"merged {len(rel)} matrices (scale {scale}); relative change mean {sum(rel)/len(rel):.4f}, max {max(rel):.4f}; "
      f"{len(tensors)} tensors written to {out}")
