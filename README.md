<div align="center">

# ⚡ AI Launch Commands

**One-command launches for local LLMs — tuned profiles, flags, and scripts
for running large mixture-of-experts models on a single consumer GPU.**

[Qwen4-35B-A3B](#qwen4-35b-a3b-abliterated) · 35B params · 3B active · 300K context · vision · RTX 4070 Ti SUPER 16 GB

</div>

---

## Why this repo

A 35B-parameter MoE model doesn't fit in 16 GB of VRAM — but it doesn't need to.
By keeping the trunk quantized, spilling experts and PLE weights to fast NVMe, and
tightening the KV cache, a single consumer card can serve a ~21 GB custom build with
a **300K-token context window** and vision support.

This repo collects the launch commands and Strata serve profiles that make those
models boot with one line — and documents every flag so you can rebuild the same
setup on your own hardware.

---

## Models

### Qwen4-35B-A3B (abliterated)

| | |
|---|---|
| **Architecture** | `qwen4exp_q4_lite` — Qwen4-35B-A3B MoE, custom merge |
| **Variant** | Abliterated (custom uncensored + AD shards) |
| **Size** | ~21.7 GB custom build (`UD-IQ4_XS` trunk, PLE Q4) |
| **Context** | 300,000 tokens (`64K` KV-resident) |
| **Extras** | Vision (mmproj F16), MTP speculative decoding (spec 3), int8 KV cache |
| **Hardware** | NVIDIA RTX 4070 Ti SUPER (16 GB VRAM) + NVMe expert cache |

**Launch:**

```powershell
strata serve --profile "profiles\strata-qwen4-35b-a3b-custom-qwen4-abliterated.json"
```

or, from anywhere:

```powershell
strata serve --profile "$env:LOCALAPPDATA\Strata\install\strata-qwen4-35b-a3b-custom-qwen4-abliterated.json"
```

The server comes up on `http://localhost:8080` (OpenAI-compatible API).

---

## Flag breakdown

The interesting part of the profile, and what each flag is doing:

| Flag | Value | Purpose |
|---|---|---|
| `--native` / `--native-dense-gguf` | `trunk40-UD-IQ4_XS.gguf` | Quantized trunk weights on GPU |
| `--ple-gguf` | `Qwen4-35B-A3B-PLE-Q4.gguf` | Per-layer embeddings, streamed from NVMe |
| `--expert-profile` | `40x256.bin` | Expert routing profile for the MoE layers |
| `--expert-cache` | `auto` | Expert spill/swap managed automatically against free VRAM |
| `--ple-io` | `ram` | PLE I/O buffered in system RAM |
| `--prefill` | `4096` | Prefill batch size |
| `--vram-reserve-mib` | `512` | Headroom kept free so the driver never thrashes |
| `--kv` | `int8` | Quantized KV cache — halves context memory |
| `--kv-resident` | `65536` | 64K tokens of KV pinned resident for fast first tokens |
| `--max-context` | `300000` | Full 300K context window |
| `--vision` | — | Enables the vision tower (F16 mmproj) |
| `--spec` | `2`–`3` | MTP speculative decoding for faster generation |

The full argument list lives in [`profiles/`](profiles/) — every profile is
annotated JSON, ready to diff or reuse.

---

## Scripts

| Script | What it does |
|---|---|
| [`scripts/launch-qwen4-35b.bat`](scripts/launch-qwen4-35b.bat) | Double-click launcher — boots the Qwen4 profile and opens the UI |

---

## Repo layout

```
ai-launch-commands/
├── README.md
├── profiles/
│   └── strata-qwen4-35b-a3b-custom-qwen4-abliterated.json   # launch profile (sanitized paths)
└── scripts/
    └── launch-qwen4-35b.bat                                  # one-click launcher
```

---

## Requirements

- **Strata** runtime (`strata serve` on PATH)
- **NVIDIA GPU** with CUDA 13 drivers
- ~32 GB system RAM, NVMe storage for model weights

---

<div align="center">
<sub>Managed with <a href="https://github.com/strata-market/strata">Strata</a> · Built on an RTX 4070 Ti SUPER</sub>
</div>