"""Opt-in live, local-only browser integration. Uses real GitHub, model and WASI."""

import itertools
import json
import subprocess
from pathlib import Path
import os
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

import studio
from lab import engine, sandbox, service, source

REPO = "https://github.com/jkoppel/QuixBugs"
SHA = "4257f44b0ff1181dedaedee6a447e133219fcebf"
MODULE = "python_programs/max_sublist_sum.py"
FUNCTION = "max_sublist_sum"
CASES = "json_testcases/max_sublist_sum.json"
BUG = (
    "Maximum contiguous sublist sum is wrong when the running sum becomes negative. "
    "A new sublist can start at any position. An empty sublist is allowed."
)
GUARDS = [
    dict(file=MODULE, function=FUNCTION, args=[arg], expected=expected)
    for arg, expected in [([], 0), ([-10, 7, 1], 8), ([1, -3, 6, -1, 4], 9)]
]


def independent_check(diff):
    """Apply the actual download outside the project and compare with a separate oracle."""
    sha, files = source.github(
        REPO, SHA, dict(file=MODULE, function=FUNCTION, cases=CASES)
    )
    assert sha == SHA
    with tempfile.TemporaryDirectory() as d:
        path = Path(d, MODULE)
        path.parent.mkdir()
        path.write_text(files[MODULE])
        for args in [["--check"], []]:
            subprocess.run(
                ["git", "apply", *args, "-"], input=diff, cwd=d, check=True, text=True
            )
        assert path.read_text() == engine.apply_diff(files[MODULE], diff)
        files[MODULE] = path.read_text()
    print("Git applies to fresh snapshot", sha, flush=True)
    # Reference oracle uses exhaustive slices, independently of the candidate implementation.
    vectors = [list(t) for t in itertools.product(range(-2, 3), repeat=4)]
    rows = []
    for start in range(0, len(vectors), 125):
        batch = vectors[start : start + 125]
        tests = []
        for v in batch:
            expected = max(
                sum(v[left:right]) for left in range(5) for right in range(left, 5)
            )
            tests.append(
                dict(file=MODULE, function=FUNCTION, args=[v], expected=expected)
            )
        result = sandbox.wasi(files, tests, sandbox.Job())
        assert len(result) == len(batch) + 6 and all(r["ok"] for r in result), result[
            :8
        ]
        rows.extend(x for x in result if x["name"].startswith("boundary/"))
    print(len(rows), "additional length-four vectors passed")


def exercise(browser, url):
    page = browser.new_page(viewport={"width": 1440, "height": 844})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_default_timeout(15000)
    loc = page.locator
    page.goto(url + "#new")
    loc("[name=repo]").fill(REPO)
    loc("[name=ref]").fill(SHA)
    loc("[name=bug]").fill(BUG)
    loc("[name=scope]").select_option("function")
    for name, value in [
        ("modulePath", MODULE),
        ("symbol", FUNCTION),
        ("casePath", CASES),
        ("count", "2"),
        ("attempts", "2"),
    ]:
        loc(f"[name={name}]").fill(value)
    loc("#projectForm summary").click()
    loc("[name=boundaries]").fill(json.dumps(GUARDS))
    with page.expect_response(
        lambda r: r.url.endswith("/api/jobs") and r.request.method == "POST"
    ) as pending:
        loc("#projectForm button").click()
    response = pending.value
    if response.status != 202:
        raise RuntimeError(response.status)
    key = response.json()["id"]
    loc("[data-cancel]").wait_for()
    loc('[data-view="Evidence"]').click()
    expect(loc(".dynamic .center")).to_contain_text(
        "Baseline · 3/9 passed", timeout=110000
    )
    loc('[data-view="Logs"]').click()
    loc("[data-replay]").wait_for(timeout=1000000)
    row = studio.STORE.get("local", key)
    print(json.dumps(row), flush=True)
    if row.get("verdict") != "Verified":
        raise RuntimeError("No verified patch produced")
    r = row["result"]
    assert r["sha"] == SHA and len(r["base"]) == 9
    agent = next(a for a in r["agents"] if a["id"] == r["winner"])
    assert len(agent["clean"]) == 9 and all(t["ok"] for t in agent["clean"])
    for width in [1440, 390]:
        page.set_viewport_size({"width": width, "height": 844})
        for view in [
            "Overview",
            "Investigations",
            "Evidence",
            "Logs",
            "Code diff",
            "Results",
        ]:
            loc(f'[data-view="{view}"]').click()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (
                width,
                view,
            )
        with page.expect_download() as dl:
            loc(".dynamic a[download]").click()
        downloaded = dl.value.path().read_text()
        assert downloaded == agent["attempts"][-1]["diff"]
        loc("[data-replay]").click()
        loc("[data-end]").click()
        loc("[data-again]").click()
        expect(loc("[name=ref]")).to_have_value(SHA)
        expect(loc("[name=symbol]")).to_have_value(FUNCTION)
        loc("[data-close]").click()
        print(width, "live evidence and download passed", flush=True)
    assert not errors, errors
    independent_check(downloaded)


def main():
    if os.getenv("MODEL_PROVIDER", "ollama") not in ("ollama", "gguf"):
        raise SystemExit("This test requires a local provider")
    for name in [
        "PUBLIC_HOST",
        "PARALLAX_USERS",
        "GITHUB_TOKEN",
        "ENABLE_FLY",
        "ENABLE_HOSTED",
    ]:
        os.environ.pop(name, None)
    with (
        tempfile.TemporaryDirectory() as tmp,
        studio.ThreadingHTTPServer(("127.0.0.1", 0), studio.Handler) as server,
    ):
        studio.STORE = service.Store(tmp)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                exercise(browser, f"http://127.0.0.1:{server.server_port}/")
                browser.close()
        finally:
            server.shutdown()
            studio.STORE.db.close()


if __name__ == "__main__":
    main()
