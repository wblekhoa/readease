"""ReadEase's VoxCPM2 runtime: speaks one sentence per request, over pipes.

Frozen on its own (scripts/build-voxcpm-runtime.sh) because MLX and mlx-audio
are large and only the readers who choose a VoxCPM2 voice download them; the
engine sidecar starts it on the first such sentence.

    voxcpm-server <model directory>
    voxcpm-server --version

`--version` prints VERSION and exits without loading a model. Otherwise it
writes one JSON line when ready, `{"ready": true, "metal": bool, "version":
str}`, then reads
one JSON request per line on stdin:

    {"text": str, "ref_audio": path, "ref_text": str, "out": path}

and answers each with one JSON line, `{"ok": true, "samples": n}` once `out`
holds the sentence as raw little-endian float32 mono at 48 kHz, or
`{"ok": false, "error": str}`. A sentence the model speaks in several
segments is one `out` file, the segments joined in order. Only those lines
travel on the channel, a private duplicate of file descriptor 1; descriptor 1
itself points at stderr from the first moment, so anything the libraries print,
Python or native, lands in the log and cannot corrupt a reply. Never touches
the network: the weights are the ones the engine downloaded and checked.
"""

import json
import os
import sys

os.environ.setdefault("HF_HUB_OFFLINE", "1")

#: The runtime's version. The engine pins one (speech/voxcpm/runtime.py,
#: RUNTIME_VERSION) and refuses any other; a test keeps the two equal, since
#: this frozen file cannot import the engine. Change it with every runtime
#: build that is published.
VERSION = "1"


def main() -> int:
    if sys.argv[1:] == ["--version"]:
        print(VERSION)  # before any heavy import: the installer runs this
        return 0
    if len(sys.argv) != 2:
        print("usage: voxcpm-server <model directory> | --version", file=sys.stderr)
        return 2
    # Before any import that could print: replies get a private duplicate of
    # fd 1, and fd 1 itself (what native code writes to) becomes stderr.
    channel = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)
    sys.stdout = sys.stderr  # libraries print progress; the channel stays clean

    import mlx.core as mx
    import numpy as np
    from mlx_audio.tts.utils import load

    def say(document: dict) -> None:
        channel.write(json.dumps(document) + "\n")
        channel.flush()

    model = load(sys.argv[1])
    say({"ready": True, "metal": bool(mx.metal.is_available()), "version": VERSION})
    for line in sys.stdin:
        try:
            request = json.loads(line)
            # A long sentence comes back in several segments: all of them.
            segments = [
                np.asarray(result.audio, dtype="<f4").reshape(-1)
                for result in model.generate(
                    str(request["text"]),
                    ref_audio=str(request["ref_audio"]),
                    ref_text=str(request["ref_text"]),
                )
            ]
            if not segments:
                raise ValueError("the model returned no audio")
            audio = np.concatenate(segments)
            audio.tofile(str(request["out"]))
            say({"ok": True, "samples": int(audio.size)})
        except Exception as error:  # noqa: BLE001 - one bad sentence must not end the server
            say({"ok": False, "error": f"{type(error).__name__}: {error}"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
