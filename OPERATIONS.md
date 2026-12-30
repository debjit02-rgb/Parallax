# Architecture and deployment checklist

## Repository investigation

~~~mermaid
flowchart TD
  UI[Studio] --> API[Owner and budget checks]
  API --> DB[(SQLite)]
  DB --> SSE[Owner event stream]
  SSE --> UI
  API --> SRC[Pin commit and filter files]
  SRC --> BASE[Isolated baseline]
  BASE -->|Original failure| AI[Ollama or hosted model]
  BASE -->|No failure| STOP[No recommendation]
  AI --> A[Agent A]
  AI --> B[Agent B]
  AI --> C[Agent C]
  A --> CHECK[Compare tests and regressions]
  B --> CHECK
  C --> CHECK
  CHECK -->|All pass| CLEAN[Reapply in fresh sandbox]
  CHECK -->|No pass| STOP
  CLEAN --> DB
~~~

Three agents illustrate a configurable pool. Each gets the same original snapshot and separate feedback. The independent inputs are withheld from the initial model prompt. Boundary failures give generic retry feedback. Only the original snapshot, tests, guard data and the current edit enter an executor. The QR CLI uses a separate fixed worker pool and connector.

## Disposable worker lifecycle

~~~mermaid
flowchart TD
  L[Record lease] --> C[Create ephemeral Sprite]
  C --> P[Set and read back deny-all policy]
  P -->|Confirmed| T[Run bounded harness]
  P -->|Unconfirmed| D[Destroy worker]
  C -->|Unconfirmed| W
  T -->|Success, timeout or cancel| D
  D -->|Confirmed| R[Remove lease]
  D -->|Two failures| W[Retain lease and warn operator]
~~~

The policy readback is intentionally strict. A CLI or API shape mismatch stops execution. Reconcile retained names manually if the process dies or provider confirmation fails. A lease is not proof of creation. Check organization and ownership before taking action. Never reuse the QR controller to run repository code.

## Staging template only

The Dockerfile targets WASI execution and excludes flyctl and Ollama. It defaults to Wasmtime 51.0.0. Override WASMTIME_VERSION only with a tested matching wheel. Place only a trusted CPython WASI distribution under ignored runtime/ with python.wasm and lib/. Build locally once Docker is available. The image build runs a literal sandbox smoke test as UID 10001. Never send secrets or a developer home directory as build context.

Use a single instance and persistent storage. Initialize /data/history on the mounted volume for UID 10001 with owner-only access before startup. Mounting /data hides image directory ownership. Set PUBLIC_HOST to the exact external hostname without a scheme and PARALLAX_USERS to a secret JSON mapping of unique usernames to strong random passwords of at least 16 characters. Use a TLS reverse proxy that preserves Host, enforces request and connection limits, and streams SSE without buffering. Restrict ingress to the proxy. Only /healthz bypasses user authentication. This is a liveness probe, not a provider readiness test.

Configure GITHUB_ALLOWLIST. Select a separately managed Ollama service at the allowed ollama hostname on a private network or an explicitly approved hosted provider. The template disables paid execution and inference. It does not provision an app, database volume, model, credentials or network. Keep credentials out of Git, build arguments and images.

Before production, validate the image and mounted storage on staging, restart during a job, verify auth and isolation with two owners, inspect logs and retention, and test timeouts and cleanup on authorized infrastructure. Confirm the live provider policy format, enforce external spending limits and rehearse a clean rollback. This Docker-based Machines template has not been deployed.

### Worker ownership and recovery

Set FLY_ORG to pin creation, policy requests, execution and destruction to one Fly organization. Without it the existing flyctl default applies. The controller records the target and timestamp in the lease before requesting creation. If creation is ambiguous, a name alone is insufficient proof of ownership. The controller retains the lease for operator review and avoids destroying an unconfirmed resource. After acknowledged creation it always attempts cleanup, including on cancellation, with one retry on failure.

The GGUF and packaged WASI options documented in README are for local use. The current container template uses the external CPython WASI distribution and an external model service. The private Sprite service below uses a different deployment path.

## Existing Sprite deployment

The private Studio service runs on parallax-control, port 8765, with its own service URL. Keep the Fly URL private and restricted to administrators. All authorized administrators share one workspace. The app trusts that private gateway only in the explicit SPRITE_ADMIN_ONLY mode with its expected host and loopback binding. Never enable it on a public URL. The service has no Fly CLI token. SQLite history lives in ~/.parallax-hackmas/history on the persistent controller disk. Set restrictive permissions on this directory and protect backups. No backup was configured.

The controller uses a 2048-token GGUF context, single-thread inference, one investigation at a time and a persistent cap of 12 job submissions including failures and cancellations. This limits work, not the dollar amount on the Fly account. Monitor actual usage separately. The controller accepts the samples and allowlisted GitHub projects only. Use a function contract for QuixBugs. Other repository suites and large prompts can fail. The gateway fetches each revision and archive using parallax-public. GitHub can redirect archive downloads to its codeload host.

To reproduce the installed layout in a private controller, run lab/worker_setup.sh as the Sprite user. Place the reviewed application files under ~/.parallax-hackmas/studio with node-llama-cpp 3.22.5 and the matching prebuilt CPU binding. Place the trusted Qwen3 0.6B Q4_K_M file there as qwen.gguf. Set PUBLIC_HOST to the exact private service hostname, then run bash sprite-studio.sh from a service named studio. Keep the existing http service unchanged. Never install target project dependencies.

## Distributed mode

Run Studio on an authenticated operator machine with local inference. Set FLY_ORG, FLY_CONTROLLER=parallax-control, ENABLE_FLY=yes, FLY_WORKER_POOL=qr and FLY_HTTP_POST=yes. Select Fly execution and explicitly confirm compute for each job. Only enable this mode after confirming the QR workers are dedicated to this project. The trusted controller resolves the pinned GitHub snapshot and independently checks the ranking. The host runs planning, editing and orchestration. Workers parallax-1 to parallax-3 run pinned CPython WASI in separate processes and return the harness output and temporary directory cleanup timing. The first boot downloads a digest-checked runtime and wheel. No repository code runs in that bootstrap. Persistent caches and pre-existing worker machines remain. The enabled worker pool supports Python only. MAX_SPRITES counts sandbox executions in this mode and reserves a slot for a clean rerun. The CLI does not start extra machines with this option.

The private hosted service intentionally has no credentials to dispatch other Sprites. Its Fly executor option is hidden. Use the distributed mode above for multi-Sprite runs. Without FLY_WORKER_POOL=qr the Fly adapter requests disposable Sprites which may exceed trial quotas. Do not remove existing resources to make space.

## Private pool staging checklist

This branch adds opt-in dispatch to the private service. Existing deployments remain unchanged. Keep PRIVATE_POOL unset by default. The static judge site has no worker credential or job API. The hosted app relies on Fly admin-only URL access and the exact expected host. Never expose it publicly.

1. Confirm all three dedicated workers and parallax-public remain under your control. Verify that the private controller has a compatible flyctl, connector and private service gateway. Verify cost authorization before any live attempt.
2. Require a short-lived, externally provisioned Sprites grant restricted to read and exec on parallax-1, parallax-2 and parallax-3 only. See [Fly token scopes](https://docs.fly.io/flyctl/cmd/fly_tokens_create_sprites). Confirm scope at issuance. The application checks file permissions but cannot attest an opaque token's privileges. Never place a general Fly login in this service.
3. Supply POOL_TOKEN_FILE as an absolute controller-only path outside the source tree, owned by the service user with mode 0600. Set FLY_ORG and PRIVATE_POOL=yes only for approved staging. Do not set FLY_API_TOKEN or SPRITE_TOKEN in the server environment. The CLI child gets a temporary home and a restricted token. The browser, model and repository WASI process do not receive it.
4. Validate source retrieval, three-way concurrency, identity and timing in Results. A job reserves one of eight execution slots for verification. The single active job, 12 cumulative jobs, three parallel trials and 600-second job deadline are resource limits, not billing guarantees. Use two hypotheses and two attempts initially.
5. Check that cancellation stops local dispatch. A missing cleanup acknowledgement can mean remote work outlives the CLI. A retained pool-leases file prevents reuse. Inspect that worker and confirm temporary directory removal before manually clearing only that lease. Never delete Sprites. Disable PRIVATE_POOL and revoke the short-lived grant to roll back.

## Live staging result

On 30 December 2026 a temporary copy of the Studio backend ran on parallax-control using an isolated SQLite store, a 12-minute worker grant limited to read and exec on the three named workers, and the existing GitHub connector. The production service and its database were left untouched. Use a bounded WebSocket command for the outer controller session. The single HTTP request timed out after the baseline during the first attempt. Inspect running jobs and leases before any retry.

[Staging evidence](evidence/staging.json) covers the successful retry. Two workers overlapped for 6.591 seconds by guest timestamps. A fresh WASI run verified the patch. All five directories were removed and no worker leases remained. The controller staging folder was removed. Both GGUF edit requests failed before testing. Check model resource use before enabling multiple concurrent model calls. Live cancellation, recovery under worker loss and a production browser run remain untested.

## Priority 1 private pool update

This revision is staged only. Keep the controller behind the private Sprite admin proxy. Leave PRIVATE_POOL unset for the existing local-only installation. Preserve the original QR service and reserve the workers before enabling shared execution.

For an approved operator session, check the personal organization's remaining welcome credit and runtime budget first. Run `python3 renew_workers.py` on the trusted operator machine with an authenticated flyctl. It creates a 12-minute read and exec grant restricted to parallax-1, parallax-2 and parallax-3. It sends the grant over stdin to parallax-control, writing an owner-only temporary file before atomic replacement of `~/.parallax-hackmas/workers.json`. It does not install an organization credential or refresh itself. Do not run this as a public endpoint. The operator must repeat issuance before expiry. No unattended billing or renewal loop is installed.

For a subsequently approved rollout use PRIVATE_POOL=yes, FLY_ORG=debjit-modak and the absolute POOL_TOKEN_FILE path to workers.json. Ensure the control service account owns the file. Credentials are re-read per dispatch and are rejected inside the last minute. Rotate before starting a long job. The private launcher checks the grant on startup. Keep service access restricted because exec permits arbitrary actions on a named worker. Never grant access to unrelated workloads. An opaque grant's actual scope is controlled by the issuer. Expiry metadata is an additional local guard.

One process runs GGUF at a time, with a 2,048-token compact context. GGUF_TIMEOUT defaults to 120 seconds and is clamped to 10–180 seconds. Studio prepares the first edits before sending concurrent test runs. Logs show process peak RSS, phase and completion status. Decoding JSON does not establish correctness. The verification worker must differ from the winning worker.

A worker writes a single rotating nonce receipt after its private temporary directory disappears. On the next pool job the controller compares outstanding leases against the corresponding worker's receipt. Network failures, malformed or missing receipts, stale receipts and legacy empty leases fail closed. Investigate retained leases manually when the matching receipt cannot be recovered. Never clear a lease just because a CLI process ended. Use a single active controller per pool.

The scoped trials used temporary copies with separate databases. Production upgrades, production recovery drills and unattended operator grant rotation remain outside this validation. The private UI test used authenticated HTTP responses fetched from the deployed service and replayed in Chromium. The writable UI test used a local server with a disposable database.
