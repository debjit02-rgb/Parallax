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

## 2026-12-30 · Cloud and benchmark continuation

- Starting from the tree deployed as 08044d0. Baseline 34 tests passed in 37.332 s with packaged WASI. Fly CLI v0.5.44 verified against release digest outside Git. No active Fly credentials or local Docker socket. Requested interactive authorization. No metered calls.
- Verified Fly CLI sign-in, existing private controller and parallax-public custom connector. Controller retrieved QuixBugs revision 4257f44b0f through the connector. Fly trial rejected creation of a disposable worker and a new Studio Sprite. Confirmed neither was listed after refusal. No upgrade or deletion. Evaluating existing pool option with consent.
- Added controller ranking parity, multi-edit candidate/replay support and a pinned external evaluation tool. Comparing Qwen2.5-Coder 1.5B Q4_K_M against prior local results. BuildKit daemon refused a Unix socket on this host.
- With approval to reuse the private Parallax resources, switched to the existing three-worker pool. Added a pinned small CPython 3.15.3 WASI distribution after the larger packaged runtime exceeded the HTTP startup window. Separate test processes get fresh read-only directory grants. The controller never executes the imported project directly.
- Real multi-Sprite run, QuixBugs max_sublist_sum at 4257f44b0f. The connector retrieved the pinned module and six JSONL cases. Added three independent boundaries. Baseline 4/9, first proposals both 0/9. A bounded expression-search retry passed 9/9, controller agreed on ranking, and a separate worker confirmed 9/9. 149.945 s including local Qwen2.5-Coder 1.5B, Fly CLI transport, startup and verification. All six temporary directories removed. Existing Sprites retained. The winning diff applied to a separately fetched copy and passed 625 more cases locally.
- Registered private service studio on parallax-control under Fly admin-only URL authentication. No app-level Fly or model API key. Reduced Qwen3 0.6B context after first hosted inference failed. Confirmed 302 to login without authorization, authorized website and API, persistent history after restart, successful hosted off-by-one run (57.357 s), SSE progress and cancellation (3.551 s). Chromium at 1440 and 390 using authenticated HTTPS responses passed history, byte-for-byte download, replay and retry form. The public Pages demo stays separate.
- Ten local development trials using Qwen2.5-Coder 1.5B and packaged WASI verified 3/5 samples and 2/5 QuixBugs functions. A later pagination retry change verified four repetitions. End-to-end timings include variations in model output and concurrent load. No change to the historical batch.
- Both model/backend combinations produced the same winning diff digest for max_sublist_sum. The separate hosted run took 59.725 s, with 4/9 baseline, 9/9 candidate and 9/9 clean. GCD passed 624 additional Python math.gcd oracle cases independently. Measured existing-worker CPU intervals in cloud-validation.json, marked partial by Fly. Last billing read showed $0.00 due. Delayed usage reporting prevents attributing exact cost.
- Observed a real server restart during a hosted job. The interrupted record persisted as failed with retry guidance. Browser checks use Chromium and authenticated responses fetched from the actual deployment, not Safari or a physical phone. Verification is limited to the inputs shown. No changes to the original public QR replay or GitHub main.
- Final tests passed 41/41 (6.162 s) with packaged WASI and Node 24. Local Chromium smoke passed at 1440 and 390. Frontend labels distinguish existing pool from disposable execution. Docker template parsed and runtime smoke ran locally, but no Docker image build or production Machines deployment. Trial refused additional Sprites. No user payment method, plan, or existing QR service changed.
- Re-submission of the interrupted sorting request under a fresh ID completed Verified in 127.874 s. Six of the twelve private demo job slots used for validation.

## Priority 1 · local review
Recovered GitHub archive 564faad separately from the older Mac checkout. Prior evidence is historical. No cloud use or publication.

- Fresh development evaluation using MODEL_PROVIDER=search, two agents and at most three trials each. 9/10 clean in WASI. Gregorian leap-year logic unresolved. No model inference. All 2,085 extra cases passed across the nine successful patches.
- Added AST-based redundancy filtering, dependency traversal, structural retries and bounded Python multiline replacements. Extra offline controls in heldout.py include upstream and injected faults. Baseline suite had 39 passes and two socket permission errors.

- A held-out recursive search initially passed 3/3 but failed 40/70 separate inputs. Added a clean-only holdout field and recursive progress proposals. Retest rejected 33/73, accepted 73/73, then passed 102/102 distinct cases. This case is now a regression fixture.
- Private dispatch implemented behind explicit opt-in. Added admin-only connector dispatch, isolated CLI configuration, retained ambiguous leases, worker timing and capped trials. No token minted or Fly resources contacted. Cloud replay data reproduces the recorded winning patch digest.

- Mac reconnected. All 53 tests passed including loopback HTTP and failure history. Rebuilt both recorded views and checked the patch. Started a separate Ollama 7B evaluation.
- Qwen2.5 7B Instruct via local Ollama with structural retries verified 10/10 on the development suite. Six winning model proposals, four winning structural alternatives. Audit matched every patch digest and passed 2,485/2,485 generated checks including 1800 to 2199. Inputs may overlap existing cases.
- Second full suite passed 53/53. Browser at 1280 and 390 px showed both replay modes and expandable regression evidence without horizontal overflow. Studio pagination went from 2/5 to 5/5. Cancelled a retry and checked history. Download bytes tested by Node. No real video capture available. Recording assets under demo/. Private pool still requires scoped staging and a live cleanup test. Nothing published.

- Fly staging preflight confirmed free-plan welcome credit and all four names. Found and corrected a generated worker import error. Added a real subprocess test of the trusted worker wrapper and WASI boundary.
- First staging HTTP command timed out after the 4/9 baseline. Controller check found no remaining dispatch process or unresolved leases. Retried over a bounded WebSocket session.
- 2026-12-30 private controller staging completed using a 12-minute read/exec grant for the three existing workers. Source retrieved via parallax-public. Baseline 4/9, clean rerun 9/9 in 169.726 s total. Two overlapping workers for 6.591 s by guest clocks. All three used. Five cleanup acknowledgements, no outstanding worker leases and controller staging removed. Winning diff SHA-256 matches demo/max_sublist_sum.diff. Both GGUF edit calls failed before testing. Structural search produced the winning edit.
- 54/54 local tests passed. No production service changes. Remaining checks include live cancellation and failure recovery. Billing snapshot after validation showed no amount due. See evidence/staging.json.

## Deployment 2026-12-30

Published 547fd26 on main as a fast-forward from 564faad. Its tree is identical to local bc235f9. GitHub Tests and Pages deployment succeeded. The public HTML, CSS, cloud replay data, replay controls and investigation JS matched the release byte for byte.

Updated the existing private Studio service on parallax-control. The previous application directory and a checked SQLite backup are retained alongside the deployment. No jobs were running before restart. Six history records remained after restart. The private controller served the updated UI assets and rejected direct anonymous access via the Fly gateway redirect. Default execution remains serial WASI. Worker dispatch requires a fresh scoped grant and opt-in. No production repair job was triggered.

## Priority 1 continuation from published 547fd26
- Separate worktree from fetched GitHub history. The Mac-only cf730f1 is unavailable and unchanged. Baseline 54/54. Independent reapplication of recorded seven-billion-parameter Ollama winners reproduced the full 2,485-case audit byte for byte. Six model winners and four structural. No new 7B run.
- Initial Fly billing showed $1.00 welcome credit and zero due. Production controller has 984 MiB total RAM, 511 MiB swap, Node 26 and the published model.py. Prior evidence only captured generic inference failures. No historical OOM diagnosis is possible from those records alone.
- Added serial GGUF admission, phase diagnostics, bounded context and pre-dispatch model edits for parallel Fly trials. Added per-trial worker tracking, independent verification exclusion, expiring scoped grant delivery and nonce-based recovery.
- Local Chromium workflows passed at 1440 and 390. Playwright with fetched authenticated Studio responses also passed both widths for history, exact patch download, replay and retry prefilling. No production job submitted.
- Live controller staging reran QuixBugs 4/9 to 9/9 and off_by_one 3/5 to 5/5. All initial GGUF edits decoded and reached real workers. Both winners were structural. No OOM event recorded during the monitored controller probe.
- Real 1 ms worker deadline, forced worker exception and cancellation with a delayed response retained leases. The initial receipt checker rejected valid evidence preceded by CLI notices. The corrected version matched a single whole nonce line, recovered the previous lease and cleared all three follow-up leases. Temporary staging removed. Billing $0.99 welcome credit and $0.00 due.
- Historical function study started at 0/5. Added generic AST operators, restored documented input tuples in the Tornado adapter and preserved all expected outputs. Final structural rerun 4/5, with youtube-dl unresolved. This is a development rerun after inspecting failures. See evidence/historical-functions.json for every round.
- Local model wins on off_by_one (81/81 additional checks) and date (400/400). Three other development probes rejected. Expanded test suite 65/65, replay byte check passed, both browser widths passed including a fresh search-mode WASI repair.
- A third scoped staging run tested the date sample with structural retries disabled. Both proposed edits ran in parallel. The model winner went from 3/5 to 5/5, was verified on a different worker, then passed a separate local WASI reapplication on all 400 years. Across these three selected runs, one model winner and two structural winners. All 17 completed sandbox dispatches acknowledged cleanup. Both staging directories were removed. Final Fly check showed $0.99 welcome credit remaining and $0.00 due. No new machines, production release or push.
- These tests support serialized inference on the small controller. The largest peak RSS was 881,476 KiB. The original generic errors do not prove a historical OOM. The cancellation drill interrupted an active worker command during a delayed reply after guest cleanup. The controller kill and dropped connection tests were local. A failed cleanup receipt was tested locally and a real CLI notice triggered quarantine in staging. No production crash drill was performed.
- Remaining release gates include an authorized production rollout and full live UI exercise, a fresh blind repository benchmark, and an operator-managed scoped renewal process. Workers run Python WASI only. The Mac-only checkpoint still needs comparison before integrating these changes.

## ZIP integration and fresh function check

Integrated the b40c075 source archive onto cf730f1, preserving the six Mac deployment notes. The archive did not include the original commit objects. All 65 tests passed on the controller in a temporary copy with isolated history before rollout.

Fresh structural search only, pinned QuixBugs revision 4257f44b0ff1181dedaedee6a447e133219fcebf. Run python3 blind_functions.py with the source ZIP and WASI_HOME. Two proposals, three attempts and two reserved checks per case. No tuning after selection. No verified repairs in five attempts. bucketsort, get_factors and next_permutation were rejected. bitcount and levenshtein encountered WASI runtime errors. Results repeated with diagnostic output. This evaluates new functions within a known repository, without an LLM. No claim about blind AI accuracy.

## Historical guard study after 272c782
- Local Qwen2.5-Coder 1.5B, WASI, two hypotheses and one model edit each. Single historical file from TheAlgorithms/Python issue #14495. Used a cached snapshot with the module as the only editable context. Zero must raise ValueError. Exception message not checked.
- Published baseline and guard-only change rejected. After excluding documentation from model edits the model repaired the zero condition. 2/3 to 8/8 including five reserved inputs, then 100/100 extra positive integers. Structural search independently succeeded. This is a development rerun.
- 67 tests passed. Live private Studio accepted a separate date job with local GGUF on the hosted controller and WASI, 3/5 to 5/5. No distributed pool used. No deployment.
