# Parallax

[Open the interactive report](https://debjit02-rgb.github.io/Parallax/) · [See the failing build](https://github.com/debjit02-rgb/Parallax/actions/runs/52571916669) · [Run the tests](https://github.com/debjit02-rgb/Parallax/actions/workflows/tests.yml)

A student scans a 60-second QR pass exactly 60 seconds after it was issued. Should it work? The specification says no. The original function says yes.

Parallax investigates that discrepancy. A local model proposes three changes from a bounded set. Separate workers try each change against the same eight checks. Only a unique full pass earns a downloadable patch. The report shows the failed alternatives, including the almost-correct fix that rounds 59.5 seconds to 60.

## Explore the evidence

Select a candidate and toggle **Failures only**. Move the age slider between 59.5 and 60.0 seconds to compare the original and proposed behavior. The slider is a browser simulation of a fixed 60-second pass. The test table shows the recorded Python results. The public page cannot launch paid compute or write to your repositories.

## Start the private dashboard

Run `python3 studio.py` from the project directory and open http://127.0.0.1:8765. Choose **Offline presets**, **GitHub + Qwen** or **Fly + Qwen**. Only the last mode uses cloud compute. Select **Investigate** to refresh the report. Studio accepts one run at a time, binds to loopback and keeps the previous report on failure. Stop it with Ctrl+C. Do not expose this server to the public internet.

## Run offline

Python 3.10+ is enough for the preset run.

```sh
git clone https://github.com/debjit02-rgb/Parallax.git
cd Parallax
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

## Architecture and limits

1. The host dispatches a read-only incident check to parallax-control. The custom Fly connector routes three public GitHub reads through its gateway and pins the API version. Source outside the single reviewed fixture is rejected.
2. The controller reproduces the baseline. Qwen runs on the developer's machine through Ollama. Its JSON must identify three distinct alternatives from six allowed expressions.
3. The host dispatches the candidate programs concurrently to parallax-1, parallax-2 and parallax-3. Recorded durations include transport and cold starts.
4. The host and controller independently compare the results. Missing data, failed requests and disagreement stop report generation. A tie or no passing candidate yields no patch.
5. The CLI writes a self-contained report. Keep previous runs by passing --out with a new filename.

This is a focused demonstration of a QR boundary regression. It does not execute arbitrary repository code, monitor all builds, or prove a patch correct beyond the checks shown. The original failing function is retained for repeatable investigations.
