# Parallax

One failing build, several competing fixes. Parallax compares candidate patches in isolated sandboxes, flags regressions and reruns the strongest candidate on a fresh snapshot. The developer downloads the diff for review.

[Run on a Fly Sprite](https://judge--parallax-control--default--debjit-modak.sprites.app/) · [Run in your browser](https://debjit02-rgb.github.io/Parallax/live/) · [Watch the 89-second demo](https://youtu.be/VgQYXBCd0xw) · [Fly run evidence](https://debjit02-rgb.github.io/Parallax/#cloud)

The public judge service uses the parallax-public GitHub connector on the controller Sprite and runs two structural agents in separate WASI processes. Only two pinned examples are accepted. One job runs at a time with a 45-second cooldown and 30 starts total. The private Studio remains admin-only. If busy, use the browser option.

Choose **Maximum sublist sum** or **Balanced parentheses**. The browser runs the project's Python structural search in a Pyodide worker, compares three candidates, and tests a passing edit against 100 generated inputs in a fresh namespace. Expand a rejected diff to see the regression count. The downloaded patch targets the pinned QuixBugs revision. The public browser path uses no cloud credentials or model inference. The Fly panel separately replays the recorded Sprite investigations, including the model proposals.

[Published QR replay](https://debjit02-rgb.github.io/Parallax/#run/demo) · [Local judge preview](docs/index.html#cloud) · [Recording guide](demo/SHOTLIST.md) · [Operations](OPERATIONS.md)

![Original Studio workspace showing three QR patches and their test evidence](demo/images/ParallaxWorkspace.jpg)

[Desktop landing page](demo/images/ParallaxLanding.jpg) · [Phone layout](demo/images/ParallaxMobile.jpg). These screenshots predate the new replay panel.

## Why Sprites

The [Hack-mas](https://fly.io/hackmas/) demonstration uses an existing controller, a public GitHub connector and three dedicated workers. Each worker receives a read-only source snapshot through a fresh WASI process. Click **Explore cloud runs** in this build to compare two recorded investigations of the same QuixBugs revision. Each model proposal lost four previously passing checks. Expression search found the verified change. The download matches the recorded patch SHA-256 in both runs.

```mermaid
flowchart TD
  UI[Private Studio] --> C[Controller and SQLite]
  C --> G[parallax-public connector]
  G --> S[Pinned snapshot]
  S --> A[Planner and candidate edits]
  A --> P{Executor}
  P --> L[Local WASI]
  P --> W[Three Sprite workers]
  W --> R[Compare tests and regressions]
  L --> R
  R --> V[Fresh rerun and reserved checks]
  V --> D[Review diff or reject]
  V --> C
```

## Reading the results

| Evidence | Result | Scope |
|---|---|---|
| [Private pool staging](evidence/staging.json) | 4/9 to 9/9, 169.726 s | Three workers used, two concurrent. Both model edits failed. Structural search recovered the verified patch. |
| [Distributed recording](cloud-validation.json) | 4/9 to 9/9, 149.945 s | Operator orchestration, three existing workers, six cleaned sandboxes |
| Private recording | 4/9 to 9/9, 59.716 s | Serial controller WASI with a different model. Timings are not a speed comparison |
| Prior Qwen2.5-Coder 1.5B development batch | 5/10 | Earlier AI-assisted runs |
| [Qwen2.5 7B Instruct with structural retries](evidence/qwen7b.jsonl) | 10/10 | Six model patches and four structural winners. [2,485/2,485 extra checks](evidence/qwen7b-audit.jsonl) including 400 consecutive years |
| [New offline development run](evidence/development.json) | 9/10 | Two structural search agents, three attempts each, no LLM |
| [Separate generated checks](evidence/audit.jsonl) | 2,085/2,085 | Successful patches only, some inputs can overlap development data |

Search alone still fails on Gregorian dates. Qwen corrected the century rule. The simple divisibility expression lacks century rules. Pagination needed a one-based offset, LIS needed a running maximum, powerset lost untransformed elements and the parentheses predicate ignored remaining depth. These informed the search operators. This is a development set, not an independent AI accuracy estimate.

[External controls](evidence/held.jsonl) extract functions as text from pinned public ZIPs. QuixBugs recursive search initially passed three checks but failed 40/70 extra cases. Reserving those 70 until clean verification eliminated the weak patch. A revised candidate passed another 102 cases. Boltons clamp and more-itertools powerset were healthy controls with separately seeded defects. Clamp remained partial because no baseline check passed. The two-module iterator fixture passed 4/4. A contradictory specification was rejected. No upstream defect is claimed in those two libraries.

## Repeat without cloud usage

Configure WASI_HOME and Wasmtime using the original setup instructions. Download the GitHub source ZIP at [QuixBugs](https://github.com/jkoppel/QuixBugs/tree/4257f44b0ff1181dedaedee6a447e133219fcebf), [Boltons](https://github.com/mahmoud/boltons/tree/d31d821d56c8f7756af9c30a864077f2e5855321) and [more-itertools](https://github.com/more-itertools/more-itertools/tree/a49d0c5db3087f8788b0c0c9cf11769e1240850d). Keep the QuixBugs commit ZIP. The two control ZIPs expect master prefixes and the exact commit comment. Do not change test data to fit another revision.

    export MODEL_PROVIDER=search
    python3 offline_eval.py ~/Downloads/QuixBugs-4257*.zip > /tmp/parallax-result.jsonl
    python3 independent.py ~/Downloads/QuixBugs-4257*.zip /tmp/parallax-result.jsonl
    python3 heldout.py ~/Downloads
    python3 build_replays.py
    node check_replay.cjs

To reproduce the hybrid run, export MODEL_PROVIDER=ollama, OLLAMA_MODEL=qwen2.5:7b-instruct and STRUCTURAL_RETRY=yes before running offline_eval.py and independent.py with a separate output path. The structural retries won on pagination, LIS, powerset and parentheses. Generated checks can overlap the development inputs. Results depend on model output. Keep the two result sets separate. The local offline profile never silently substitutes for a missing model. Final checks use the boundary JSON format and are submitted only to clean verification. Neither downloads nor this static page apply changes to repositories.

## Private Fly demo and evidence

[Open the private Studio](https://studio--parallax-control--default--debjit-modak.sprites.app/#studio) with an authorized Fly administrator account. The public QR demo remains available without login. The private deployment runs on a single controller Sprite, with a local GGUF model, the parallax-public connector and isolated WASI tests. The separate distributed mode runs tests on three existing Sprites, with local inference in the orchestration process. See [cloud evidence](cloud-validation.json) and [operations](OPERATIONS.md).

## Start the private dashboard

From the project directory with Python 3.10+ run these commands.

    python3 -m unittest -v
    python3 studio.py

Open http://127.0.0.1:8765/#studio using the numeric host. Use **Run QR demo locally** for a fresh, offline preset run, or **New investigation** for a sample or GitHub project. Stop with Ctrl+C. Keep this development server on loopback.

### Run an investigation

1. Use the existing Python environment with the wasmtime binding installed. Set WASI_HOME to the absolute directory containing your trusted CPython python.wasm and matching lib/ directory. This runtime is external to the project. No direct host fallback exists.
2. Start the existing Ollama service. Defaults are http://127.0.0.1:11434 and qwen2.5:7b-instruct. OLLAMA_URL and OLLAMA_MODEL override them. Check your environment before starting Studio.

       python3 -c "import wasmtime, os, pathlib; p=pathlib.Path(os.environ['WASI_HOME']); assert (p/'python.wasm').is_file() and (p/'lib').is_dir()"
       ollama list

3. Select a sample or enter an HTTPS github.com/owner/repository URL, branch or commit, and a specific failing case. Only submit code you are authorized to share with the selected executor and model. Private repositories require a read-only GITHUB_TOKEN and a comma-separated GITHUB_ALLOWLIST of owner/repo names. Hosted Studio requires an allowlist for all GitHub requests.
4. For Python, supply independent boundary cases as a JSON array. For example, for a function in src/units.py use the following shape.

       [{"file":"src/units.py","function":"stock","args":[-3],"expected":0}]

5. Inspect the baseline, attempts, regressions and clean rerun. Only a verified last attempt offers a patch download. Review the diff and use git apply --check against the recorded revision. Retry opens the form again, pinned to the recorded commit when available. Replay reads saved events and runs no code.

### Optional local runtimes

The existing WASI_HOME and Ollama settings remain the defaults. For a separate packaged CPython sandbox, use Python 3.11 or newer. The first sandbox start compiles WebAssembly and can take several minutes. Keep its cache on private local storage.

    python3 -m venv .venv-parallax
    source .venv-parallax/bin/activate
    python3 -m pip install -r requirements-wasi.txt
    export WASI_RUNTIME=package
    python3 -m unittest -v
    python3 studio.py

The packaged runtime grants read-only access to a temporary snapshot. It has a 25-second guest deadline, memory and output limits and no host execution fallback. The separate parent timeout includes compilation time. The external WASI_HOME runner remains available by unsetting WASI_RUNTIME.

For optional GGUF inference, install Node 24 and a trusted local instruct model compatible with node-llama-cpp. Install the binding in the project directory. The commands below affect only your current shell and local dependencies. Model weights are excluded from this repository.

    npm install --no-save --no-package-lock --ignore-scripts node-llama-cpp@3.22.5
    export MODEL_PROVIDER=gguf
    export GGUF_PATH="/absolute/path/to/your-model.gguf"
    python3 studio.py

This mode requires a compatible prebuilt CPU binding. Each model request uses a separate process. For Python, an unsuccessful model edit can lead to bounded expression search on retry. The search ranks substitutions using terms from the bug and hypothesis. The attempt panel states which mechanism proposed each patch. Both paths use the same test and verification rules.

### Focused GitHub checks

**Test scope** defaults to the discovered suite. For a standalone Python module with checked-in test data, choose **One Python function**. Enter the module path, symbol and JSONL path. Each nonblank line must contain an argument array and its expected return value, for example [[3, 5], 8]. Maximum 200 rows. Only the chosen module and generated tests from those rows enter the sandbox. Other files, dependencies and repository tests are excluded. Supply additional independent cases for the same function. Treat recommendations as scoped to the exercised inputs.

### Live integration check

From a development environment configured with a local model and WASI, install Playwright and its Chromium browser. Keep model and runtime environment variables in the same terminal.

    python3 -m pip install playwright
    python3 -m playwright install chromium
    python3 browser_check.py
    python3 live_check.py

The second script starts a disposable Studio instance, fetches the pinned public MIT-licensed [QuixBugs module](https://github.com/jkoppel/QuixBugs/blob/4257f44b0ff1181dedaedee6a447e133219fcebf/python_programs/max_sublist_sum.py) and its JSON cases, runs real local inference and WASI execution, and checks the UI and patch downloads at two widths. It rejects hosted inference and strips cloud credentials from its process. A new model run can fail. If a patch wins, it checks the download on another copy, then tests every length-four vector over the integers from −2 to 2 against an exhaustive sublist oracle. It never applies the patch to this working tree.

### Scope and evidence

- Python uses standard library unittest and synchronous zero-argument test functions. No installation, builds, pytest fixtures, services or project-specific commands. Python tests take precedence in mixed repositories. The loader filters files and rejects oversized snapshots, so this is a subset of the repository.
- The optional Sprite adapter also supports built-in node:test suites on a preinstalled Node runtime. TypeScript requires native type stripping and compatible syntax. JS/TS results are partial at best. No npm install or Python boundary calls on Node.
- The model proposes up to five hypotheses with up to three attempts each. GGUF uses single-line repairs. Set MULTI_EDIT=yes for Ollama or hosted inference to propose up to four line replacements in one atomic patch. Each edit must match one unique original line in an allowed file. Only reproduced original failures proceed. Checks must preserve names and order. Passing candidates are ranked by diff length and reapplied on a fresh snapshot. Verification also requires an original passing check and independent boundary cases. Passing tests are evidence for the selected inputs. The runner cannot attest that hostile code reported truthful results.
- DATA_DIR defaults to .parallax. Protect this folder like the source itself. SQLite stores prompts supplied by users, source excerpts in diffs, test failures and events. Studio lists the last 100 owner-scoped investigations and keeps 50 QR runs in memory. On restart interrupted jobs become failed and require manual retry. Cancellation is cooperative during provider I/O. One server process per database.
- MAX_JOBS defaults to 2, CONCURRENCY to 3, JOB_SECONDS to 900 and MAX_SPRITES to 8 per investigation. Disposable mode uses a separate Sprite for each baseline, attempted execution and clean rerun. The optional QR worker pool reuses existing machines with fresh WASI snapshots. Budget exhaustion can prevent verification. No provider dollar limit is enforced by this app.
- Hosted inference requires MODEL_PROVIDER=hosted, MODEL_URL (HTTPS), MODEL_NAME, MODEL_KEY, ENABLE_HOSTED=yes and explicit per-run consent. It sends selected source and test context to the configured provider. ENABLE_FLY=yes and consent enable disposable Sprites. Keep both disabled until authorized. If a cleanup warning appears, reconcile the exact names under DATA_DIR/leases with your Fly organization before further runs. Never delete unrelated Sprites.

### Validation

    python3 -m unittest -v
    python3 compare.py --qr
    python3 benchmark.py
    python3 compare.py

The first comparison only runs the trusted QR presets. The last two commands require the local sandbox. The benchmark appends an Ollama batch to bench-results.jsonl or writes local GGUF runs separately to bench-gguf.jsonl. Use python3 compare.py --results bench-gguf.jsonl for those trials. The comparison replays the latest ordered batch of executed patches in WASI, checks test names and outcomes, and times worker pools of 1, 3, 3 and 1. It excludes planning, inference, GitHub, baseline and final verification. Historical JSONL is ignored by Git.

Optional browser check with Playwright and Chromium installed in a development environment.

    python3 browser_check.py

The check uses a temporary SQLite database and report directory. It exercises a real QR run, saved evidence when available, invalid input, a missing runtime and controlled cancellation. Set CHROMIUM_PATH only to override Playwright's installed browser.

See [architecture and deployment](OPERATIONS.md) for configuration. See [engineering log](PROGRESS.md) for measured results and gaps.

### Additional local evaluation

With the local model and WASI configured, choose fresh output paths. The evaluation reads five standalone QuixBugs modules and their JSONL data at one pinned revision. It never imports repository code on the host. The independent checker uses separate reference calculations for GCD and maximum sublist sum if a winner exists. The paired measurement repeats a full investigation with one, two, two and one worker. Model outputs, trial counts and host load can vary.

    python3 evaluate.py --output .parallax/external.jsonl
    python3 verify_external.py .parallax/external.jsonl
    python3 evaluate.py --paired pagination --output .parallax/paired.jsonl

## QR demo and legacy CLI

[Open the interactive report](https://debjit02-rgb.github.io/Parallax/) · [See the failing build](https://github.com/debjit02-rgb/Parallax/actions/runs/52571916669) · [Run the tests](https://github.com/debjit02-rgb/Parallax/actions/workflows/tests.yml)

A student scans a 60-second QR pass exactly 60 seconds after it was issued. Should it work? The specification says no. The original function says yes.

Parallax investigates that discrepancy. A local model proposes three changes from a bounded set. Separate workers try each change against the same eight checks. Only a unique full pass earns a downloadable patch. The report shows the failed alternatives, including the almost-correct fix that rounds 59.5 seconds to 60.

## Explore the evidence

Select a candidate and toggle **Failures only**. Move the age slider between 59.5 and 60.0 seconds to compare the original and proposed behavior. The slider is a browser simulation of a fixed 60-second pass. The test table shows the recorded Python results. The public page cannot launch paid compute or write to your repositories.

## Run offline

Python 3.10+ is enough for the preset run.

```sh
python3 -m unittest -v
python3 run.py
open report.html
```

On Linux use xdg-open. To review a downloaded patch, run `git apply --check /path/to/parallax.patch`. No command in the app commits or merges a patch.

## Run with Qwen and GitHub

Install Ollama and GitHub CLI. Sign in with gh and make sure Ollama is running.

```sh
ollama pull qwen2.5:7b-instruct
python3 run.py --run 52571916669 --ai
```

The optional model receives only the test contract, failed case names and allowed alternatives. It cannot supply executable source. Its explanations can be wrong. The measured results decide the recommendation. Omit --ai for deterministic experiments. The GitHub run must be the manual incident workflow in this repository with the expected failed step and reviewed fixture. The regular test workflow should stay green.

## Run on Fly Sprites

Install flyctl with Sprites 2 support and sign in. The following provisioning commands are for a fresh personal organization only. Cloud usage can incur charges. Reuse existing Sprites if already provisioned.

```sh
flyctl sprites create parallax-control -o personal --skip-console --idle-timeout 30s --max-cpus 1 --max-ram-gb 1
for n in 1 2 3; do
  flyctl sprites create parallax-$n -o personal --skip-console --idle-timeout 30s --max-cpus 1 --max-ram-gb 1 --ephemeral-disk
done
flyctl sprites api -o personal /v1/oauth/connections/custom_api -X POST -H 'Content-Type: application/json' -d @connector.json
flyctl sprites connectors find parallax-public -o personal -s parallax-control
```

Use the [custom API connector](https://docs.fly.io/sprites/api/connectors/create-a-custom-api-connector) named parallax-public. The create call updates an existing connector with that name. Check for conflicts before provisioning. The value in the access_token field is the public API version string. Fly inserts it into X-GitHub-Api-Version on requests to api.github.com. No private GitHub token or GitHub OAuth authorization is needed. The gateway grants access to Sprite names beginning with parallax-control. Calls are subject to GitHub's unauthenticated rate limits.

```sh
python3 run.py --run 52571916669 --ai --fly
```

Use --local-source alongside --fly to use gh on the host while keeping cloud execution. This mode does not exercise the Fly connector. The footer identifies which path produced the report.

## QR architecture and limits

1. The host dispatches a read-only incident check to parallax-control. The custom Fly connector routes three public GitHub reads through its gateway and pins the API version. Source outside the single reviewed fixture is rejected.
2. The controller reproduces the baseline. Qwen runs on the developer's machine through Ollama. Its JSON must identify three distinct alternatives from six allowed expressions.
3. The host dispatches the candidate programs concurrently to parallax-1, parallax-2 and parallax-3. Recorded durations include transport and cold starts.
4. The host and controller independently compare the results. Missing data, failed requests and disagreement stop report generation. A tie or no passing candidate yields no patch.
5. The CLI writes a self-contained report. Keep previous runs by passing --out with a new filename.

This is a focused demonstration of a QR boundary regression. It does not execute arbitrary repository code, monitor all builds, or prove a patch correct beyond the checks shown. The original failing function is retained for repeatable investigations.


## Frontend development

The static site in docs/ runs directly with HTML, CSS and JavaScript. No package install or build is needed. Run `python3 -m http.server 8080 --bind 127.0.0.1 --directory docs` to test the public demo separately. The replay uses the recorded cloud results in docs/ui/demo.js and illustrative timing. It never starts a worker.

Studio serves the same UI on loopback, injects its form token and accepts the original form POST on /start. A JSON Accept header requests a run identifier. QR runs poll /state. Repository investigations use /events/<id> for live evidence. The CLI embeds the shared report components and styles in standalone files. Geist and Geist Mono are served locally under their included SIL Open Font Licenses.

Measured local runs and known limitations are recorded in [PROGRESS.md](PROGRESS.md) and [validation.json](validation.json).

## Priority 1 evaluation

See [private staging runs](evidence/priority1-staging.json), [local model probes](evidence/local-gguf.json), [historical function runs](evidence/historical-functions.json) and [operator guidance](OPERATIONS.md). Development results do not establish performance on arbitrary repositories.

With the existing Wasmtime environment active and WASI_HOME set, run the local suite and evaluation from the project root.

```sh
python3 -m unittest -v
MODEL_PROVIDER=search python3 generalize.py /tmp/parallax-snapshots
python3 browser_check.py
node check_replay.cjs
```

The browser check requires Playwright and Chromium. Set CHROMIUM_PATH if using a separate binary. The study fetches pinned source files for five BugsInPy cases and verifies SHA-256 before AST extraction. Only the selected historical functions and thin adapters run in WASI. The loader and context are scoped to isolate repair quality from retrieval and dependency installation. Two visible checks reproduce a failure and preserve a control. Additional cases are held back until clean verification. The original mixed run failed all five. Subsequent search-only rounds explored broader AST changes, fixed tuple conversion in the Tornado adapter and added multiline slice support. Final structural performance on these now-known cases was 4/5. The youtube-dl regex remained unresolved. No expected outputs changed. A new blind evaluation is needed.
