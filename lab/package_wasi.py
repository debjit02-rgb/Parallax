"""Optional self-contained WASI distribution, called in a dedicated process."""

import sys
from wasi_python import Grant, run

result = run(
    ["-B", "-c", sys.stdin.read()],
    grants=[Grant(sys.argv[1], "/repo")],
    env={"PYTHONHASHSEED": "42"},
    fuel=12_000_000_000,
    deadline_s=25,
    memory_bytes=256 * 1024 * 1024,
    output_bytes=300_000,
)
if result.trapped or result.truncated or result.exit_code:
    sys.exit(
        f"WASI execution stopped: {result.trapped or result.truncated or result.exit_code}"
    )
sys.stdout.buffer.write(result.stdout)
