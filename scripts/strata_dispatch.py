r"""strata — global launcher dispatcher (paired with strata.cmd on PATH).

    strata serve                      DeepSeek-V4.1-Flash-UD-IQ1_M on http://127.0.0.1:8080
    strata serve --profile <config>   deepseek41 arch -> the DeepSeek stack (F:\Strata\dsv41-stack)
                                      anything else   -> the current Strata terminal bundle
    strata serve --plan ...           the terminal CLI's dry-run plan (loads nothing)
    strata <command> ...              the terminal CLI (doctor, models, bench, ...)

Every serve run goes straight to the right bundle's serve/server.py --engine strata:

  * The DeepSeek stack is control 0.1.59 — the last bundle whose server.py knows the
    deepseek41 family (conversation slots, shared-prefix start, temperature/top_p 1.0
    defaults, the DSML template, vision routing).  Newer controls retired the family at
    the CLI layer, but their serve path still plans a deepseek41 config fine, so --plan
    and every CLI-level mode go to the terminal bundle either way.
  * Other models (Qwen4-35B-A3B and friends) run from terminal\current, whose server.py
    accepts --open — the terminal CLI's serve subcommand does not.

A port guard runs before any launch: server.py sets SO_REUSEADDR, so a second server can
silently steal a taken port and requests would land on whichever bound first.
"""

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

LOCAL = Path(os.environ.get("LOCALAPPDATA", "")) / "Strata"
DS4_ROOT = Path(r"F:\Strata\dsv41-stack")
DS4_CONFIG = LOCAL / "install" / "strata-deepseek-v4.1-flash-ud-iq1_m.json"
CURRENT = LOCAL / "terminal" / "current"

CLI_ONLY = {"--plan", "--output", "--json"}      # flags only the terminal CLI's serve understands
STRIP = {"--quiet", "--no-batch-telemetry"}      # flags the direct server.py runs do not need
CONFIG_FLAGS = {"--profile", "--config"}

HELP = """strata — one-command local LLM launches

  strata serve                     DeepSeek-V4.1-Flash-UD-IQ1_M on http://127.0.0.1:8080
  strata serve --profile <config>  route by the config's arch: deepseek41 -> the DeepSeek
                                   stack (control 0.1.59), anything else -> the current
                                   Strata terminal bundle
  strata serve --plan ...          the terminal CLI's dry-run plan (loads nothing)
  strata <command> ...             forwarded to the Strata terminal CLI
                                   (doctor, models, bench, profile, ...)

  DeepSeek config:  {}
  Terminal bundle:  {}

Flags after `serve` pass through (--open, --port, --host, --parallel, ...).
A launch refuses to start when its port is already serving.
""".format(DS4_CONFIG, CURRENT)


def fail(message, code=2):
    print("strata: " + message, file=sys.stderr)
    raise SystemExit(code)


def config_ref(argv):
    """Split a serve invocation into (config ref or None, the remaining argv)."""
    path, rest = None, []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg in CONFIG_FLAGS and i + 1 < len(argv):
            path = argv[i + 1]
            i += 2
            continue
        for flag in ("--profile=", "--config="):
            if arg.startswith(flag):
                path = arg[len(flag):]
                i += 1
                break
        else:
            rest.append(arg)
            i += 1
    return path, rest


def read_config(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def arch_of(path):
    try:
        return str(read_config(path).get("arch") or "")
    except (OSError, ValueError):
        return ""


def port_of(path, default):
    try:
        return int(read_config(path).get("port") or default)
    except (OSError, ValueError, TypeError):
        return default


def flag_port(args, default):
    for i, arg in enumerate(args):
        if arg == "--port" and i + 1 < len(args):
            try:
                return int(args[i + 1])
            except ValueError:
                return default
        if arg.startswith("--port="):
            try:
                return int(arg[len("--port="):])
            except ValueError:
                return default
    return default


def port_busy(port):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.settimeout(0.5)
            return probe.connect_ex(("127.0.0.1", port)) == 0
    except OSError:
        return False


def guard_port(port, what):
    if port_busy(port):
        fail("port {} is already serving — that is {}.\n"
             "       Stop it first, or launch this one on another port with --port.".format(port, what), 4)


def bundle_python(root):
    candidate = root / "python" / "python.exe"
    return str(candidate) if candidate.exists() else None


def run(command, cwd=None):
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONNOUSERSITE"] = "1"
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    try:
        return subprocess.call(command, cwd=str(cwd) if cwd else None, env=env)
    except OSError as exc:
        fail("could not start {}: {}".format(command[0], exc), 5)


def serve_terminal_cli(args):
    python = bundle_python(CURRENT)
    if python is None:
        fail("no Python in {} — is the Strata terminal installed?".format(CURRENT), 5)
    raise SystemExit(run([python, str(CURRENT / "strata.py"), *args]))


def serve_with(root, config_path, extra):
    python = bundle_python(root)
    if python is None:
        fail("no Python in {} — the bundle is missing".format(root), 5)
    if not config_path.exists():
        fail("run config not found: {}".format(config_path), 3)
    port = flag_port(extra, port_of(config_path, 8080))
    guard_port(port, "a Strata server ({})".format(arch_of(config_path) or "unknown family"))
    command = [python, str(root / "serve" / "server.py"),
               "--engine", "strata",
               "--config", str(config_path),
               "--port", str(port), *extra]
    raise SystemExit(run(command, cwd=root))


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(HELP, end="")
        return 0
    if argv[0] != "serve":
        serve_terminal_cli(argv)
        return 0
    rest = argv[1:]
    if any(arg in CLI_ONLY or arg.startswith("--output") for arg in rest):
        serve_terminal_cli(argv)                       # a CLI-level dry run or output mode
        return 0
    ref, stripped = config_ref(rest)
    extra = [a for a in stripped if a not in STRIP]
    if ref is not None:
        path = Path(ref)
        if not path.is_absolute():
            path = Path.cwd() / path
        if arch_of(path) == "deepseek41":
            serve_with(DS4_ROOT, path, extra)
        else:
            serve_with(CURRENT, path, extra)
        return 0
    serve_with(DS4_ROOT, DS4_CONFIG, extra)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))