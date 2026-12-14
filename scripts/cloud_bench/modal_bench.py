"""Run bench_tts.py on Modal's serverless GPUs and CPUs, one machine type each.

Modal bills by the second and its Starter plan includes $30 of free usage
each month, so this whole run (~20-30 machine minutes) fits inside the free
credit. Steps for the owner are in README.md next to this file.

    uv run --with modal modal run scripts/cloud_bench/modal_bench.py
    uv run --with modal modal run scripts/cloud_bench/modal_bench.py --only L4

Results land in scripts/cloud_bench/results/ as JSON plus a summary table.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent

# Modal list prices, read from modal.com/pricing on 14/12/2026 (USD/second).
GPU_PER_SECOND = {
    "T4": 0.000150,
    "L4": 0.000206,
    "A10": 0.000275,
    "L40S": 0.000553,
}
CPU_CORE_PER_SECOND = 0.0000131  # one physical core = 2 vCPU
MEM_GIB_PER_SECOND = 0.00000222
# What each container asks for besides the GPU, so the price is the whole bill.
CORES, MEM_GIB = 4, 16
CPU_ONLY_CORES = 8


def hourly(gpu: str | None) -> float:
    cores = CORES if gpu else CPU_ONLY_CORES
    per_second = cores * CPU_CORE_PER_SECOND + MEM_GIB * MEM_GIB_PER_SECOND
    if gpu:
        per_second += GPU_PER_SECOND[gpu]
    return round(per_second * 3600, 4)


image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("espeak-ng", "libsndfile1")
    .pip_install("vieneu[cuda]==3.6.3", "kokoro>=0.9.4", "soundfile")
    .env({"HF_HUB_DISABLE_TELEMETRY": "1"})
    .add_local_dir(str(HERE), "/bench", ignore=["results", "__pycache__"])
)
models = modal.Volume.from_name("readease-bench-hf-cache", create_if_missing=True)
app = modal.App("readease-cloud-bench", image=image)


def _run(args: list[str]) -> list[dict]:
    import os
    import subprocess

    os.environ["HF_HOME"] = "/cache/hf"
    results = []
    for extra in args:
        out = f"/tmp/{abs(hash(extra))}.json"
        command = ["python", "/bench/bench_tts.py", *extra.split(), "--out", out]
        print("$", " ".join(command), flush=True)
        done = subprocess.run(command)
        if done.returncode == 0:
            results.append(json.loads(Path(out).read_text()))
        else:
            results.append({"error": f"exit {done.returncode}", "args": extra})
    models.commit()
    return results


def _gpu_args(gpu: str) -> list[str]:
    price = hourly(gpu)
    label = f"Modal {gpu}"
    return [
        f"--engine vieneu --device cuda --price-per-hour {price} --label {label.replace(' ', '_')}",
        f"--engine kokoro --device cuda --price-per-hour {price} --label {label.replace(' ', '_')}",
    ]


# Modal refuses the whole app when it declares a GPU function and the account
# has no payment method, even if only the CPU function is called. Without a
# card: BENCH_CPU_ONLY=1 ... modal_bench.py --only CPU
CPU_ONLY = os.environ.get("BENCH_CPU_ONLY") == "1"
TARGETS: dict = {}

if not CPU_ONLY:

    @app.function(gpu="T4", cpu=CORES, memory=MEM_GIB * 1024, timeout=1800, volumes={"/cache": models})
    def bench_t4() -> list[dict]:
        return _run(_gpu_args("T4"))


    @app.function(gpu="L4", cpu=CORES, memory=MEM_GIB * 1024, timeout=1800, volumes={"/cache": models})
    def bench_l4() -> list[dict]:
        return _run(_gpu_args("L4"))


    @app.function(gpu="A10", cpu=CORES, memory=MEM_GIB * 1024, timeout=1800, volumes={"/cache": models})
    def bench_a10() -> list[dict]:
        return _run(_gpu_args("A10"))


    @app.function(gpu="L40S", cpu=CORES, memory=MEM_GIB * 1024, timeout=1800, volumes={"/cache": models})
    def bench_l40s() -> list[dict]:
        return _run(_gpu_args("L40S"))

    TARGETS.update({"T4": bench_t4, "L4": bench_l4, "A10": bench_a10, "L40S": bench_l40s})


@app.function(cpu=CPU_ONLY_CORES, memory=MEM_GIB * 1024, timeout=2400, volumes={"/cache": models})
def bench_cpu() -> list[dict]:
    price = hourly(None)
    return _run([
        f"--engine vieneu --device cpu --precision int8 --cpu-procs 1,2,4,8 --price-per-hour {price} --label Modal_CPU_{CPU_ONLY_CORES}core",
        f"--engine vieneu --device cpu --precision fp32 --cpu-procs 1,4 --price-per-hour {price} --label Modal_CPU_{CPU_ONLY_CORES}core_fp32",
        f"--engine kokoro --device cpu --price-per-hour {price} --label Modal_CPU_{CPU_ONLY_CORES}core",
    ])


TARGETS["CPU"] = bench_cpu


@app.local_entrypoint()
def main(only: str = "") -> None:
    chosen = [t.strip() for t in only.split(",") if t.strip()] or list(TARGETS)
    calls = {name: TARGETS[name].spawn() for name in chosen}
    out_dir = HERE / "results"
    out_dir.mkdir(exist_ok=True)
    everything = []
    for name, call in calls.items():
        try:
            results = call.get()
        except Exception as error:
            results = [{"label": name, "error": repr(error)[:300]}]
        everything.extend(results)
        (out_dir / f"modal-{name}.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    import sys

    sys.path.insert(0, str(HERE))
    from summarize import table

    text = table(everything)
    (out_dir / "summary.md").write_text(text)
    print(text)
