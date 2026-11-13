"""ReadEase's VoxCPM2 runtime: speaks one sentence per request, over pipes.

Frozen on its own (scripts/build-voxcpm-runtime.sh) because MLX and mlx-audio
are large and only the readers who choose a VoxCPM2 voice download them; the
engine sidecar starts it on the first such sentence.

    voxcpm-server <model directory>

Writes one JSON line when ready, `{"ready": true, "metal": bool}`, then reads
one JSON request per line on stdin:

    {"text": str, "ref_audio": path, "ref_text": str, "out": path}

and answers each with one JSON line, `{"ok": true, "samples": n}` once `out`
holds the sentence as raw little-endian float32 mono at 48 kHz, or
`{"ok": false, "error": str}`. Only those lines go to stdout; anything the
libraries print goes to stderr. Never touches the network: the weights are the
ones the engine downloaded and checked.
"""

import json
import os
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: voxcpm-server <model directory>", file=sys.stderr)
        return 2
    channel = sys.stdout
    sys.stdout = sys.stderr  # libraries print progress; the channel stays clean

    import mlx.core as mx
    import numpy as np
    from mlx_audio.tts.utils import load

    def say(document: dict) -> None:
        channel.write(json.dumps(document) + "\n")
        channel.flush()

    model = load(sys.argv[1])
    say({"ready": True, "metal": bool(mx.metal.is_available())})
    for line in sys.stdin:
        try:
            request = json.loads(line)
            result = next(model.generate(
                str(request["text"]),
                ref_audio=str(request["ref_audio"]),
                ref_text=str(request["ref_text"]),
            ))
            audio = np.asarray(result.audio, dtype="<f4").reshape(-1)
            audio.tofile(str(request["out"]))
            say({"ok": True, "samples": int(audio.size)})
        except Exception as error:  # noqa: BLE001 - one bad sentence must not end the server
            say({"ok": False, "error": f"{type(error).__name__}: {error}"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
