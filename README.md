<div align="center">

# ⚡ AI Launch Commands

**One-command launches for local LLMs — tuned profiles, flags, and scripts
for running large mixture-of-experts models on a single consumer GPU.**

[Qwen4-35B-A3B](#qwen4-35b-a3b-abliterated) · [DeepSeek-V4.1-Flash](#deepseek-v41-flash-ud-iq1_m) · [Muse-Glimmer-1.5](#muse-glimmer-15-uncensored-30b) · RTX 4070 Ti SUPER 16 GB

</div>

---

## Why this repo

A 35B-parameter MoE model doesn't fit in 16 GB of VRAM — but it doesn't need to.
By keeping the trunk quantized, spilling experts and PLE weights to fast NVMe, and
tightening the KV cache, a single consumer card can serve a ~21 GB custom build with
a **300K-token context window** and vision support.

The bigger prize is **DeepSeek-V4.1-Flash-1214 (UD-IQ1_M)**: a ~260 GB MoE that keeps
its experts and engram in system RAM and NVMe, streams what doesn't fit, and still
answers at **~9 tok/s** on the same 16 GB card — with vision and a DSpark draft model.

This repo collects the launch commands and Strata serve profiles that make those
models boot with one line — and documents every flag so you can rebuild the same
setup on your own hardware.

---

## The `strata` command

All three models launch through one global command. It lives in [`scripts/`](scripts/) —
copy `strata.cmd` and `strata_dispatch.py` to a directory on your PATH
(e.g. `%USERPROFILE%\.local\bin`) and `strata` works from anywhere:

```powershell
strata serve                                  # DeepSeek-V4.1-Flash on http://127.0.0.1:8956
strata serve --profile <config.json>          # routed by the config's arch
strata serve --plan --profile <config.json>   # dry-run plan, loads nothing
strata doctor                                 # anything else -> the Strata terminal CLI
```

Routing rules (all in [`scripts/strata_dispatch.py`](scripts/strata_dispatch.py)):

| Invocation | Where it runs |
|---|---|
| `strata serve` (bare) | DeepSeek stack — `F:\Strata\dsv41-stack`, port **8956** |
| `strata serve --profile <deepseek41 config>` | DeepSeek stack — control **0.1.59**, the last whose `server.py` knows the `deepseek41` family |
| `strata serve --profile <any other config>` | `terminal\current` — the current Strata bundle |
| `strata serve --plan …` / `--output` / `--json` | the Strata terminal CLI (dry run, no engine load) |
| any other command | the Strata terminal CLI |

Before every launch the dispatcher checks the target port: Strata's server sets
`SO_REUSEADDR`, so a second server would silently *steal* a taken port and requests
would land on whichever bound first. A busy port is a refusal, not a race.

Port map: **every model serves on 8956** — DeepSeek-V4.1-Flash, Qwen4-35B-A3B and
Muse Glimmer 1.5 all bind 8956, so the Claude interface's gateway keeps pointing at
whichever model is up. Run one at a time — the dispatcher refuses a busy port.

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

The server comes up on `http://localhost:8956` (OpenAI-compatible API).

### DeepSeek-V4.1-Flash (UD-IQ1_M)

| | |
|---|---|
| **Architecture** | `deepseek41` — DeepSeek-V4.1-Flash MoE, 384 experts / 6 active |
| **Variant** | UD-IQ1_M quant mix (IQ1_S … Q8_0, ~1.95 bpw experts), 1214 build |
| **Size** | ~260 GB on disk — engram 110.9 GB, routed experts 132.2 GB, DSpark Q8_0 8.0 GB |
| **Context** | 65,536 tokens (`--max-context 65536` — the model's native window; RoPE YaRN ×16 reaches 1,048,576) |
| **Extras** | Vision (BF16 mmproj), DSpark draft model, ~36 GB RAM expert store, engram |
| **Speed** | ~9.2 tok/s decode, tuned (DSpark on @ 0.65, block 3, 28 CPU threads) |
| **Hardware** | NVIDIA RTX 4070 Ti SUPER (16 GB VRAM) + 64 GB DDR5 + NVMe |

**Launch:**

```powershell
strata serve
```

or with the profile named explicitly:

```powershell
strata serve --profile "$env:LOCALAPPDATA\Strata\install\strata-deepseek-v4.1-flash-ud-iq1_m.json"
```

The server comes up on `http://localhost:8956` — OpenAI- **and** Anthropic-compatible
(`/v1/messages` is served, which is what the Claude interface points at). The first
load reads ~260 GB, so give it a few minutes (`engine_ready_s: 3600` covers it).

> **Why the 0.1.59 stack?** Strata retired the `deepseek41` family from control
> v0.2.14 onward (`strata_control/retired.py`): newer builds refuse the config at
> launch/model-list level, and their `server.py` no longer carries the family's
> conversation slots, shared-prefix start, sampling defaults (temperature/top_p 1.0),
> DSML template and vision routing. The engine itself (`strata-dsv41` 0.1.59, cuda13)
> is still the newest in the feed — the retirement is control-side only. The `strata`
> command routes around it: the DeepSeek run uses the 0.1.59 stack's `server.py`,
> everything else uses `terminal\current`.

### Muse Glimmer 1.5 (Uncensored 30B)

| | |
|---|---|
| **Architecture** | `muse-glimmer` — dense 30B, 52 layers; GPT-2-style BPE, vocab 202,048 |
| **Origin** | Uncensored community merge; single-file GGUF, IQ4_XS quant |
| **Size** | 15.2 GB GGUF (14.2 GiB) |
| **Context** | 300,000 tokens (`--max-context 300000`) |
| **Config** | Dense single-file quant (`--native` / `--native-dense-gguf`), int8 KV cache, vision tags kept (mmproj = the GGUF itself), no speculative decoding |
| **Served on** | RTX 4070 Ti SUPER 16 GB + 32 GB+ system RAM |

Launch it:

```powershell
strata serve --profile "$env:LOCALAPPDATA\Strata\install\strata-muse-glimmer-custom-uncensored-30b.json"
```

Then `http://localhost:8956`, or `--open` for the UI.

> **Tokenizer caveat:** the GGUF ships `pre="llama4"`, a pre-tokenizer the Strata
> tokenizer module doesn't know. The fix: the tokenizer was extracted from the GGUF
> into its own five-file directory (`vocab.json`, `merges.txt`, `token_type.json`,
> `tokenizer.json`, `chat_template.jinja`) with `pre` omitted, so the server falls
> back to its Qwen-style BPE default with merges applied — which is exactly right for
> this GPT-2 vocabulary.

---

## Flag breakdown

### Qwen4-35B-A3B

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

### DeepSeek-V4.1-Flash

| Flag | Value | Purpose |
|---|---|---|
| `--pack` | `deepseek-v4.1-flash-ud-iq1_m` | Manifest-only pack — the tensors stay in place under `F:\LLM_Files\Deepseek` |
| `--max-context` | `65536` | The model's native 64K window — the Claude harness needs ~43K tokens just for its system prompt, so 30K wall'd every fresh session |
| `--eos` | `1` | Single EOS token |
| `--vision` | `on` | BF16 vision tower (mmproj) |
| `--prefill-chunk` | `8192` | Prefill chunk size — at 16384 the engine's working set halves the expert slots that fit on the GPU; 8192 keeps ~700 resident |
| `--reserve-mib` | `900` | VRAM headroom so the display driver never pages to RAM |
| `--dspark` | `on` | Load the DSpark draft model (Q8_0) even with 132 GB of routed experts — measured +5% |
| `--dspark-conf` | `0.65` | Draft acceptance threshold — the sweep peak was 0.45–0.65; 0.65 won the tune |
| `--dspark-block` | `3` | Shorter draft block (pack default 5) — measured 8.4 vs 8.0 tok/s |
| `--cpu-threads` | `28` | All logical threads for the CPU expert lane — measured 9.15 vs 8.71 (20 physical) |
| `DS4_FAT_ROWS` (env) | `64` | Fatter row buffers: +5.5% prefill for 77 MB of VRAM |

Plus run-config settings (not engine flags): `reasoning_effort: medium`,
`fit_max_tokens: true` (generation limits fitted to the window, never capped),
`prevent_sleep`, `api_monitor`, `engine_ready_s: 3600`, and the `tuned` block
`tune.py` left behind (7.6 → 9.2 tok/s).

### Muse Glimmer 1.5

| Flag | Why |
|---|---|
| `--native`, `--native-dense-gguf` | The single-file IQ4_XS quant, loaded as a dense model |
| `--prefill` 4096 | Prompt-ingest batch size |
| `--vram-reserve-mib` 512 | Headroom for the vision encoder and CUDA workspace |
| `--kv` int8 | Halves KV-cache memory vs fp16 — the 300K window needs it |
| `--vision` | Vision tags kept; mmproj points at the GGUF itself |
| `--max-context` 300000 | The 300K window |

The run config also carries the extracted tokenizer directory (`tokenizer` key),
`effort` high and `thinking` on; no draft model, so no speculative decoding.

The full argument lists live in [`profiles/`](profiles/) — every profile is
annotated JSON, ready to diff or reuse.

---

## Scripts

| Script | What it does |
|---|---|
| [`scripts/strata.cmd`](scripts/strata.cmd) + [`scripts/strata_dispatch.py`](scripts/strata_dispatch.py) | The global `strata` command — copy both to a PATH directory |
| [`scripts/launch-deepseek.bat`](scripts/launch-deepseek.bat) | Double-click launcher — boots DeepSeek-V4.1-Flash on 8956 and opens the UI |
| [`scripts/launch-qwen4-35b.bat`](scripts/launch-qwen4-35b.bat) | Double-click launcher — boots the Qwen4 profile and opens the UI |
| [`scripts/launch-muse-glimmer.bat`](scripts/launch-muse-glimmer.bat) | Double-click launcher — boots Muse Glimmer on 8956 and opens the UI |

---

## Repo layout

```
ai-launch-commands/
├── README.md
├── profiles/
│   ├── strata-deepseek-v4.1-flash-ud-iq1_m.json            # launch profile (sanitized paths)
│   ├── strata-muse-glimmer-custom-uncensored-30b.json      # launch profile (sanitized paths)
│   └── strata-qwen4-35b-a3b-custom-qwen4-abliterated.json  # launch profile (sanitized paths)
└── scripts/
    ├── strata.cmd                                          # global `strata` command
    ├── strata_dispatch.py                                  # its routing logic
    ├── launch-deepseek.bat                                 # one-click DeepSeek launcher
    ├── launch-muse-glimmer.bat                             # one-click Muse Glimmer launcher
    └── launch-qwen4-35b.bat                                # one-click Qwen launcher
```

---

## Requirements

- **Strata** — the global `strata` command from [`scripts/`](scripts/) on PATH, CUDA 13 drivers
- **DeepSeek-V4.1-Flash**: ~260 GB model disk, the `F:\Strata\dsv41-stack` control-0.1.59 bundle, 64 GB system RAM
- **Qwen4-35B-A3B**: ~22 GB custom build, 32 GB+ system RAM
- **Muse Glimmer 1.5**: 14.2 GiB GGUF + extracted tokenizer directory, 32 GB+ system RAM
- **NVIDIA GPU** with CUDA 13 drivers (RTX 4070 Ti SUPER 16 GB here)

---

<div align="center">
<sub>Managed with <a href="https://github.com/strata-market/strata">Strata</a> · Built on an RTX 4070 Ti SUPER</sub>
</div>