# Downloaded model provenance

Model weights are not committed to this repository or embedded in the app
bundle. ReadEase downloads only the exact revisions below into its private
Application Support directory when you ask for it under Voices & models.

| Asset | Repository | Revision | Declared license | Model-card receipt |
| --- | --- | --- | --- | --- |
| VieNeu-TTS v3 Turbo backbone and preset voices | `pnnbao-ump/VieNeu-TTS-v3-Turbo` | `2da0efab622a1722125991736524f080b751ef5b` | Apache-2.0 | README SHA-256 `f8a7927b5a6f27d1ab54c63a22a3c010f8622b006c3239a691bcd014b108b2b7` |
| MOSS Audio Tokenizer Nano ONNX codec | `OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX` | `ceff0d0749bfb3fa2d61149794ec6feef0d1e1ae` | Apache-2.0 | README SHA-256 `3c7b9e9ef1c8c5e5c829a077a1d32c1f7aea1668f2bf17ead318ff04bf1e6fe4` |
| Kokoro-82M v1.0 ONNX (English voice; `onnx/model.onnx`, `tokenizer.json`, six `voices/*.bin`) | `onnx-community/Kokoro-82M-v1.0-ONNX` | `1939ad2a8e416c0acfeecc08a694d14ef25f2231` | Apache-2.0 | per-file SHA-256 pinned in `src/vieneu_reader/speech/kokoro.py` (`MODEL_FILES`); `model.onnx` `8fbea51ea711f2af382e88c833d9e288c6dc82ce5e98421ea61c058ce21a34cb` |
| misaki English lexicon (`us_gold.json`, `us_silver.json`) | `hexgrad/misaki` (GitHub, raw file download) | `fba1236595f2d2bf21d414ba6e57d25256afada3` | Apache-2.0 | SHA-256 `dc414872a49a28ae6c141463d502fd945f3b2fde040484fdc47d00cc4612686f`, `de8f67be911bb6c659187b4a65fd966b6a30e56350e0f790d763210b053ac475` |
| Hy-MT2 1.8B Q4_K_M GGUF (ReadEase translator; `Hy-MT2-1.8B-Q4_K_M.gguf`) | `tencent/Hy-MT2-1.8B-GGUF` | `a0c709d9fac510f2c807aa3af52872340dc37a4a` | Apache-2.0 | SHA-256 `dc5f44fcf1fa496ee7ad725982c0c8c553a4de00259b53af84c4b89fb0c06699` (the repository's own LFS hash), pinned in `src/vieneu_reader/translation/model.py` |
| VoxCPM2 8-bit MLX conversion (VoxCPM2 voices; `config.json`, `model.safetensors`, `special_tokens_map.json`, `tokenizer.json`, `tokenizer_config.json`) | `mlx-community/VoxCPM2-8bit` | `d52725898a0675703f7f9ddc5a4d1a3cdbb99032` | Apache-2.0 (card checked 2026-11-14; base model `openbmb/VoxCPM2`, Apache-2.0) | per-file SHA-256 pinned in `src/vieneu_reader/speech/voxcpm/model.py` (`MODEL_FILES`): `config.json` `005406ee534a26bc1821055f8c38ffa46fa6c3d3362bd04af5673a44689d92b8`; `model.safetensors` `c07c59aca742fe8f53384a3da4d8a3b3fd98ddc77066dd4bd35b51e08c34a72f`; `special_tokens_map.json` `068594063e37662c02b21acf42ebb334ef6a74fb810e68a2368f88f08351de76`; `tokenizer.json` `f8984687e4a92a3503d521396d454b7d68e9fdaab2a0288eb3536c7c1aa4bc20`; `tokenizer_config.json` `466575c55f0cf49530666c2e46ed14f26237dbd227ba7f4bb3bbec93df90edfc`; model card not hashed |

The ReadEase translator is optional too: downloaded only when
the reader asks for it under Voices & models › Translation, checked against
the pinned hash before it is marked ready, removable from the same place. It
is run by the bundled `llama-server` (llama.cpp, MIT) on 127.0.0.1 only.

The English voice is optional: nothing of it is fetched until you ask. It is
downloaded when the reader asks for it under Voices & models, every
file is checked against the hash pinned in code before the ready marker is
written, and it can be removed from the same place.

The VoxCPM2 voices are optional too: the weights are downloaded only when the
reader asks under Voices & models, every file is checked against the hash
pinned in code before the ready marker is written, and Remove deletes them.
They are spoken by `voxcpm-server`, a runtime built separately
(`scripts/build-voxcpm-runtime.sh`), signed and notarized, and published on
this repository's `voxcpm-runtime-2` release. The app downloads it with the
weights and checks it against the SHA-256 pinned in
`src/vieneu_reader/speech/voxcpm/runtime.py`; the licences of what it contains
are in its own `Legal` folder. The upstream VoxCPM2 card forbids use for impersonation, fraud or
disinformation and asks that generated speech be labelled as AI-made.

One small model ships **inside** the bundle rather than being downloaded: the
English G2P's out-of-lexicon reader, `PeterReid/graphemes_to_phonemes_en_us`
(BART, Apache-2.0 publisher declaration, revision
`a5631b285d18d59483c32c0c3379cb9fac924f4b`), exported to two ONNX graphs at
development time and carried as package data
(`src/vieneu_reader/speech/english/fallback_assets/`, 3 MB). It reads names
and terms the lexicon does not have; it never sees a whole sentence.

The upstream VieNeu model card states that its preset voices have commercial
usage permission and speaker consent. This is publisher-supplied provenance,
not an independent chain-of-title audit. Public binary release remains subject
to publisher review of those claims.
