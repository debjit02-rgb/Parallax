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
  C -->|Error| D
  T -->|Success, timeout or cancel| D
  D -->|Confirmed| R[Remove lease]
  D -->|Two failures| W[Retain lease and warn operator]
~~~

The policy readback is intentionally strict. A CLI or API shape mismatch stops execution. Reconcile retained names manually if the process dies or provider confirmation fails. A lease is not proof of creation. Check organization and ownership before taking action. Never reuse the QR controller to run repository code.

## Staging template only

The Dockerfile targets WASI execution and excludes flyctl and Ollama. It requires a trusted, matching Linux-compatible Wasmtime Python wheel version as the WASMTIME_VERSION build argument. Place only a trusted CPython WASI distribution under ignored runtime/ with python.wasm and lib/. Build locally once Docker is available. The image build runs a literal sandbox smoke test as UID 10001. Never send secrets or a developer home directory as build context.

Use a single instance and persistent storage. Initialize /data/history on the mounted volume for UID 10001 with owner-only access before startup. Mounting /data hides image directory ownership. Set PUBLIC_HOST to the exact external hostname without a scheme and PARALLAX_USERS to a secret JSON mapping of unique usernames to strong random passwords of at least 16 characters. Use a TLS reverse proxy that preserves Host, enforces request and connection limits, and streams SSE without buffering. Restrict ingress to the proxy. Only /healthz bypasses user authentication. This is a liveness probe, not a provider readiness test.

Configure GITHUB_ALLOWLIST. Select a separately managed Ollama service at the allowed ollama hostname on a private network or an explicitly approved hosted provider. The template disables paid execution and inference. It does not provision an app, database volume, model, credentials or network. Keep credentials out of Git, build arguments and images.

Before production, validate the image and mounted storage on staging, restart during a job, verify auth and isolation with two owners, inspect logs and retention, and test timeouts and cleanup on authorized infrastructure. Confirm the live provider policy format, enforce external spending limits and rehearse a clean rollback. No deployment has been performed.

### Worker ownership and recovery

Set FLY_ORG to pin creation, policy requests, execution and destruction to one Fly organization. Without it the existing flyctl default applies. The controller records the target and timestamp in the lease before requesting creation. If creation is ambiguous, a name alone is insufficient proof of ownership. The controller retains the lease for operator review and avoids destroying an unconfirmed resource. After acknowledged creation it always attempts cleanup, including on cancellation, with one retry on failure.

The GGUF and packaged WASI options documented in README are for local use. The current container template uses the external CPython WASI distribution and an external model service. Neither a production build nor a metered Sprite run has been authorized or verified in this workspace.
