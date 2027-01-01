"""Measure what a listening hour costs on a server: ReadEase Cloud, step 1.

Runs the same voices the app ships (VieNeu-TTS v3 Turbo for Vietnamese,
Kokoro-82M for English) on whatever machine it is started on, CPU or NVIDIA
GPU, and writes one JSON file with:

  * load_s            - time to load the model (cold start of a server)
  * single stream     - per sentence: time to first audio (TTFA) and
                        real-time factor (RTF = compute time / audio length)
  * throughput        - audio seconds produced per wall second when many
                        listeners are served at once:
                          GPU: static batching (VieNeu `infer_batch`), B=1..32
                          CPU: P worker processes, each with its own model
  * cost              - with --price-per-hour, USD per listening hour

The script does not import the ReadEase app; it only needs the voice
packages, so it runs on a bare rented machine:

    pip install "vieneu[cuda]==3.6.3"   # GPU  (CPU: "vieneu==3.6.3")
    pip install "kokoro>=0.9" soundfile # optional, for --engine kokoro
    python bench_tts.py --engine vieneu --device cuda --price-per-hour 0.69 --label "RunPod L4"

Nothing here touches the user's account or money: it measures one machine.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from corpus import ENGLISH, VIETNAMESE  # noqa: E402

VIENEU_SR = 48_000
KOKORO_SR = 24_000


# ── machine description ────────────────────────────────────────────────────


def machine_info(device: str) -> dict:
    info = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "cpu_model": _cpu_model(),
    }
    if device == "cuda":
        try:
            import torch

            info["gpu"] = torch.cuda.get_device_name(0)
            info["gpu_mem_gb"] = round(
                torch.cuda.get_device_properties(0).total_memory / 2**30, 1
            )
            info["torch"] = torch.__version__
        except Exception as error:  # pragma: no cover - diagnostic only
            info["gpu_error"] = repr(error)
    return info


def _cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def _sync(device: str) -> None:
    if device == "cuda":
        import torch

        torch.cuda.synchronize()


def _gpu_peak_gb(device: str) -> float | None:
    if device != "cuda":
        return None
    import torch

    return round(torch.cuda.max_memory_allocated() / 2**30, 2)


# ── VieNeu ─────────────────────────────────────────────────────────────────


def load_vieneu(device: str, precision: str, threads: int):
    from vieneu import Vieneu

    if device == "cuda":
        return Vieneu(mode="v3turbo", device="cuda", backend="pytorch")
    return Vieneu(
        mode="v3turbo", device="cpu", backend="onnx", precision=precision, threads=threads
    )


def vieneu_single_stream(tts, device: str, sentences: list[str], voice: str | None):
    """One listener: stream each sentence, as the app does today."""
    rows = []
    for text in sentences:
        _sync(device)
        start = time.perf_counter()
        first = None
        samples = 0
        for chunk in tts.infer_stream(text, voice=voice):
            if chunk is None or len(chunk) == 0:
                continue
            if first is None:
                first = time.perf_counter() - start
            samples += len(chunk)
        _sync(device)
        total = time.perf_counter() - start
        audio = samples / VIENEU_SR
        rows.append(
            {
                "chars": len(text),
                "ttfa_s": round(first or total, 3),
                "compute_s": round(total, 3),
                "audio_s": round(audio, 3),
                "rtf": round(total / audio, 4) if audio else None,
            }
        )
    return rows


def vieneu_batched(tts, device: str, sentences: list[str], voice: str | None, batch: int):
    """`batch` listeners whose sentences arrive together and share every
    forward step on the GPU. Every batch size runs the SAME workload (the
    whole corpus, repeated to 96 sentences), so the throughput figures
    compare like for like. `group_s` is how long one group of `batch`
    sentences takes: no streaming in the batched path, so it is the worst
    wait a listener sees for a whole sentence under that load."""
    workload = 96  # a multiple of every batch size tried, and 4x the corpus
    texts = (sentences * -(-workload // len(sentences)))[:workload]
    _sync(device)
    start = time.perf_counter()
    wavs = tts.infer_batch(texts, voice=voice, batch_size=batch)
    _sync(device)
    wall = time.perf_counter() - start
    audio = sum(len(w) for w in wavs) / VIENEU_SR
    groups = -(-len(texts) // batch)
    return {
        "batch": batch,
        "sentences": len(texts),
        "wall_s": round(wall, 3),
        "group_s": round(wall / groups, 3),
        "audio_s": round(audio, 2),
        "throughput_x": round(audio / wall, 2),
        "gpu_peak_gb": _gpu_peak_gb(device),
    }


_BARRIER = None


def _init_cpu_worker(barrier) -> None:
    global _BARRIER
    _BARRIER = barrier


def _cpu_worker(args):
    precision, threads, sentences, rounds = args
    os.environ["OMP_NUM_THREADS"] = str(threads)
    tts = load_vieneu("cpu", precision, threads)
    tts.infer(sentences[0])  # warm
    # Every worker loads and warms before any starts the clock, so the
    # measured window is only steady-state work running side by side.
    _BARRIER.wait()
    audio = 0
    start = time.perf_counter()
    for _ in range(rounds):
        for text in sentences:
            audio += len(tts.infer(text))
    return start, time.perf_counter(), audio / VIENEU_SR


def vieneu_cpu_parallel(precision: str, processes: int, threads: int, sentences, rounds=1):
    """`processes` independent workers, each its own model and `threads`
    ONNX threads - how a CPU server would serve several listeners."""
    import multiprocessing as mp

    ctx = mp.get_context("spawn")
    with ctx.Manager() as manager:
        barrier = manager.Barrier(processes)
        with ctx.Pool(processes, initializer=_init_cpu_worker, initargs=(barrier,)) as pool:
            results = pool.map(
                _cpu_worker, [(precision, threads, sentences, rounds)] * processes, chunksize=1
            )
    start = min(r[0] for r in results)
    end = max(r[1] for r in results)
    audio = sum(r[2] for r in results)
    return {
        "processes": processes,
        "threads_each": threads,
        "wall_s": round(end - start, 2),
        "audio_s": round(audio, 2),
        "throughput_x": round(audio / (end - start), 2),
    }


# ── Kokoro ─────────────────────────────────────────────────────────────────


def kokoro_single_stream(device: str, sentences: list[str]):
    from kokoro import KPipeline

    start = time.perf_counter()
    pipe = KPipeline(lang_code="a", device=device)
    list(pipe("Warm up.", voice="af_heart"))
    load = time.perf_counter() - start
    rows = []
    for text in sentences:
        _sync(device)
        t0 = time.perf_counter()
        first = None
        samples = 0
        for result in pipe(text, voice="af_heart"):
            if first is None:
                first = time.perf_counter() - t0
            samples += len(result.audio)
        _sync(device)
        total = time.perf_counter() - t0
        audio = samples / KOKORO_SR
        rows.append(
            {
                "chars": len(text),
                "ttfa_s": round(first or total, 3),
                "compute_s": round(total, 3),
                "audio_s": round(audio, 3),
                "rtf": round(total / audio, 4) if audio else None,
            }
        )
    return load, rows


# ── summary and cost ───────────────────────────────────────────────────────


def summarize_stream(rows: list[dict]) -> dict:
    audio = sum(r["audio_s"] for r in rows)
    compute = sum(r["compute_s"] for r in rows)
    ttfa = sorted(r["ttfa_s"] for r in rows)
    return {
        "sentences": len(rows),
        "audio_s": round(audio, 2),
        "rtf_overall": round(compute / audio, 4),
        "single_stream_x": round(audio / compute, 2),
        "ttfa_median_s": round(statistics.median(ttfa), 3),
        "ttfa_p90_s": round(ttfa[int(0.9 * (len(ttfa) - 1))], 3),
    }


def cost_per_listening_hour(price_per_hour: float, throughput_x: float) -> dict:
    """USD to produce one hour of audio when the machine is busy the whole
    time (the floor), and at 50 % / 25 % busy (what a rented always-on
    machine really sees across a day). A sentence cache lowers every figure
    by its hit rate."""
    floor = price_per_hour / throughput_x
    return {
        "price_per_hour": price_per_hour,
        "usd_per_audio_hour_full_load": round(floor, 4),
        "usd_per_audio_hour_50pct": round(floor / 0.5, 4),
        "usd_per_audio_hour_25pct": round(floor / 0.25, 4),
    }


# ── main ───────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--engine", choices=["vieneu", "kokoro"], default="vieneu")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    parser.add_argument("--precision", choices=["int8", "fp32"], default="int8",
                        help="CPU only: the ONNX build (the app ships int8)")
    parser.add_argument("--threads", type=int, default=0, help="CPU single stream threads (0 = SDK default)")
    parser.add_argument("--batches", default="1,2,4,8,16,32", help="GPU batch sizes")
    parser.add_argument("--cpu-procs", default="1,2,4", help="CPU worker process counts")
    parser.add_argument("--voice", default=None, help="VieNeu preset voice id (default voice if empty)")
    parser.add_argument("--price-per-hour", type=float, default=None, help="USD/hour of this machine")
    parser.add_argument("--label", default="", help="e.g. 'RunPod L4 pod'")
    parser.add_argument("--out", default=None, help="where to write the JSON result")
    parser.add_argument("--quick", action="store_true", help="fewer sentences, for a smoke test")
    args = parser.parse_args()

    report: dict = {
        "label": args.label,
        "engine": args.engine,
        "device": args.device,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "machine": machine_info(args.device),
    }

    if args.engine == "kokoro":
        sentences = ENGLISH[:4] if args.quick else ENGLISH
        load, rows = kokoro_single_stream(args.device, sentences)
        report["load_s"] = round(load, 2)
        report["single_stream"] = summarize_stream(rows)
        report["single_stream_rows"] = rows
        best = report["single_stream"]["single_stream_x"]
    else:
        sentences = VIETNAMESE[:6] if args.quick else VIETNAMESE
        start = time.perf_counter()
        tts = load_vieneu(args.device, args.precision, args.threads)
        report["load_s"] = round(time.perf_counter() - start, 2)
        report["voices"] = [v for _, v in tts.list_preset_voices()]
        voice = args.voice or None
        # Warm: first call compiles kernels / allocates; not a listener's cost.
        tts.infer(sentences[3], voice=voice)
        if args.device == "cuda":
            tts.infer_batch(sentences[:4], voice=voice, batch_size=4)

        rows = vieneu_single_stream(tts, args.device, sentences, voice)
        report["single_stream"] = summarize_stream(rows)
        report["single_stream_rows"] = rows
        best = report["single_stream"]["single_stream_x"]

        if args.device == "cuda":
            report["batched"] = []
            for batch in [int(b) for b in args.batches.split(",") if b]:
                try:
                    result = vieneu_batched(tts, args.device, sentences, voice, batch)
                except Exception as error:  # out of memory, mostly
                    result = {"batch": batch, "error": repr(error)[:300]}
                    report["batched"].append(result)
                    break
                report["batched"].append(result)
                print(f"  batch {batch:>3}: {result['throughput_x']}x real time, "
                      f"{result['group_s']} s per group", flush=True)
                best = max(best, result["throughput_x"])
        else:
            del tts
            cores = os.cpu_count() or 1
            report["cpu_parallel"] = []
            for procs in [int(p) for p in args.cpu_procs.split(",") if p]:
                if procs > cores:
                    break
                threads = max(1, cores // procs)
                result = vieneu_cpu_parallel(args.precision, procs, threads, sentences[:12])
                report["cpu_parallel"].append(result)
                print(f"  {procs} procs x {threads} threads: {result['throughput_x']}x real time",
                      flush=True)
                best = max(best, result["throughput_x"])

    report["best_throughput_x"] = best
    if args.price_per_hour:
        report["cost"] = cost_per_listening_hour(args.price_per_hour, best)

    summary = report["single_stream"]
    print(json.dumps({k: report[k] for k in ("label", "engine", "device", "load_s")}, ensure_ascii=False))
    print(f"single stream: RTF {summary['rtf_overall']}, first audio median "
          f"{summary['ttfa_median_s']} s (p90 {summary['ttfa_p90_s']} s)")
    print(f"best throughput: {best}x real time")
    if "cost" in report:
        print(f"cost: ${report['cost']['usd_per_audio_hour_full_load']} per audio hour at full load")

    out = args.out or f"bench-{args.engine}-{args.device}-{int(time.time())}.json"
    Path(out).write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
