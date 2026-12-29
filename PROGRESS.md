# Parallax engineering log

- Local checkpoint a977a8d preserves the reviewed frontend. No push, release or cloud provisioning authorized.
- Audit: Python standard library, vanilla JS, in-memory Studio. Existing engine only accepts the QR sample. Keep it as an explicit demo.
- Docker daemon unavailable. No untrusted checkout will execute on the host. Test the model on reviewed training fixtures and verify cloud orchestration separately.
- Next: repository snapshot, evidence-driven agents, isolated runner, persistent jobs, UI, tests and deployment bundle.

- Implemented lab/ source analysis, WASI and Sprite runners, bounded Ollama/hosted planner, retries and clean verification. Installed Wasmtime outside the repo for real local runs.
- First Ollama pass verified 3/5. Fixed boolean keyword validation and added regression context before rerunning. No Fly resources used.
- Added SQLite jobs, SSE, authentication options, live UI, replay, cancel and retry. Pending: deployment configuration, comparative timings and browser validation.

## 2026-12-29 · ZIP recovery
- Recovered source, UI, standalone report and 10 historical rows. Original Git metadata, SQLite history and leases absent. Local baseline 6264926 is separate from Mac history.
- Initial suite passed 11/11. Recorded Ollama batches show 3/5 then 5/5. Mac processes are inaccessible. Linux workspace lacks Docker, CPython WASI, Wasmtime, Ollama and flyctl.
- Found recursive locking on /state, no direct QR launch from Studio and weak inventory checks.

### Implementation and verification
- Repaired /state locking, added compact history, direct run lookup, QR launch, explicit spending checks, live SSE evidence, stricter test inventory, clean rerun handling, per-trial timings and bounded Sprite cleanup with a retained lease and startup warning.
- Python, JS and TS runner checks use literal reviewed tests only. Authorized GitHub archive, competing hypotheses and cleanup tests use mocks. No uploaded repository or model patch ran directly on the host.
- Historical last batch has 12 executed attempts. WASI comparison stopped before execution because WASI_HOME is absent. QR-only comparison (15 local launches per round, 1/3/3/1 workers) measured 0.552920, 0.410415, 0.335003, 0.756910 s. Ratio of median wall times 1.757x, excluding inference.
- Chromium executable missing. A separate Chrome session could not reach workspace loopback. browser_check.py remains unverified. No real cloud or paid requests made.

### Delivery checkpoint
- Local tests passed 27/27 with Python 3.12 and Node 24, including owner-scoped active cancellation and retry, real HTTP/SSE failure delivery, and harness output for handwritten Python, JavaScript and TypeScript cases. Browser scripts passed combined Node syntax checking. The QR CLI reproduced 6/8 before and 5/8, 8/8 and 7/8 after.
- All five historical winners have clean passing records and their diffs pass git apply --check against the matching sample. No fresh inference or WASI results are claimed.
- Added Dockerfile, build exclusions, fly.toml.example, architecture and operations documentation. Parsed the TOML locally. Image build, volume permissions, browser checks, true third-party repository coverage, authenticated model integration and disposable Sprite lifecycle still require staging validation. Node verification remains partial. Review every proposed diff.
- No production deployment, push or submission. Apply the update only to the matching working tree. Original Mac Git history was not included.

## 2026-12-30 · Runtime validation
- Bootstrapped separate development dependencies outside the tree. Chromium 143 reproduced a QR form submission failure. The launcher selector matched the body as well as the button. Scoped it to the button. Chromium passed both 1440×844 and 390×844 runs, with imported evidence for the dynamic view and a controlled cancellation gate.
- Confirmed CPython in WASI with the wasi-python wheel and a CPU-only Qwen3 0.6B GGUF inference smoke test. Integrating these as optional providers without changing existing Mac defaults.
- Replayed 12 recorded candidate executions in four WASI rounds. All 48 inventories and pass/fail outcomes matched. Sequential 18.484565 and 14.789199 seconds. Parallel 8.345590 and 6.269271 seconds. Median ratio 2.277x. This covers execution only.
- Added opt-in CPU GGUF inference and a separate packaged WASI runtime. Unassisted Qwen3 0.6B rejected the sorting sample and failed to fix an external pinned function. Added labelled, bounded Python expression search for GGUF retries. Model suggestions and expression search use the same patch restrictions and verification.
- Added explicit one-function contract mode. Reads one module and checked-in JSON lines from a pinned GitHub ZIP. Excludes unrelated modules, reference implementations and other tests. The UI shows that scope and pins retry to the saved revision.
- First hybrid live browser check against jkoppel/QuixBugs at 4257f44b0ff1181dedaedee6a447e133219fcebf completed in 82,004 ms. Baseline 3/9, candidate and clean rerun 9/9. One agent failed during local inference. Both viewports passed live run evidence, download, replay and retry checks. The winning edit came from expression search after a rejected model output.

### Local release verification
- Local recovery checkpoint 7df8878. Two further live Studio investigations of the same pinned QuixBugs function completed in 52,955 and 54,830 ms. Both generated real Qwen hypotheses and tested distinct expression-search retries. Each winner passed 9/9 and a clean 9/9. The competing retry passed 2/9. Downloads were byte-checked in desktop and mobile Chromium. Independent application to a fresh snapshot and comparison against an exhaustive reference passed all 625 length-four lists over integers −2 through 2.
- Scope is one dependency-free function plus all six original JSONL rows and three additional cases. The repository's full pytest suite was not run. The model did not author the winning expression. See validation.json for trial origins, timing, verdicts and diff digests.
- Fresh local five-sample run using Qwen3 0.6B Q4_K_M with expression search during development verified 2/5. Off-by-one and sorting passed. Discount calculation, leap year and pagination were rejected. This batch preceded the final inference bounds and retry handling adjustments. Do not report the historical Ollama 5/5 as this model's performance.
- 34 automated tests passed with packaged WASI and Node 24. Expanded Chromium smoke checks passed at 1440×844 and 390×844, including QR presets, replay controls, responsive candidate selection, filters, all evidence tabs, downloads, retry and controlled cancellation. No physical phone or Safari coverage.
- Fly calls remain mocked. Added org selection, lease metadata and tests for cancellation and unconfirmed creation. The adapter retains ambiguous leases for review. Docker, live Fly, hosted models and the Mac environment remain unverified. No paid usage, deployment, submission or push.
