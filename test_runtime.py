"""Contract, retry, and optional real sandbox checks. No host execution of repository code."""

import io
import json
import os
import unittest
import zipfile
from unittest.mock import Mock, patch
from lab import engine, model, mutations, sandbox, service, source

SPEC = dict(file="lib/bounds.py", function="positive", cases="examples/bounds.jsonl")
MODULE = "def positive(n):\n    return n >= 0\n"
CASES = "[[0],false]\n[[10],true]\n"
GUARD = dict(file=SPEC["file"], function=SPEC["function"], args=[-1], expected=False)


class Contracts(unittest.TestCase):
    def test_pinned_scope(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as z:
            z.writestr("snapshot/" + SPEC["file"], MODULE)
            z.writestr("snapshot/" + SPEC["cases"], CASES)
            z.writestr("snapshot/answer.py", "unused")
        opener = Mock()
        opener.open.side_effect = [
            io.BytesIO(json.dumps({"sha": "1" * 40}).encode()),
            io.BytesIO(archive.getvalue()),
        ]
        with (
            patch.dict(os.environ, {}, clear=True),
            patch("urllib.request.build_opener", return_value=opener),
        ):
            sha, files = source.github(
                "https://github.com/example/project", "main", SPEC
            )
        self.assertEqual(sha, "1" * 40)
        self.assertEqual(set(files), {"lib/bounds.py", "test_parallax_contract.py"})
        self.assertEqual(files["test_parallax_contract.py"].count("def test_row"), 2)

    def test_invalid_scope(self):
        for change in [
            {"file": "../a.py"},
            {"file": "test_bad.py"},
            {"cases": "../rows.json"},
            {"cases": "answer.py"},
            {"function": "eval()"},
            {"function": None},
        ]:
            with self.assertRaises(ValueError):
                source.validate_contract({**SPEC, **change})
        for rows in ["[]", "", "[[1],NaN]", "[1, true]", CASES * 101]:
            with self.assertRaises(ValueError):
                source.contract_snapshot(
                    {SPEC["file"]: MODULE, SPEC["cases"]: rows}, SPEC
                )

    def test_expression_search(self):
        files = {SPEC["file"]: MODULE}
        pool = mutations.ranked(files, set(files), "strict boundary")
        self.assertEqual(len(pool), 1)
        changed, diff = engine.patch(files, set(files), pool[0][2])
        self.assertIn("return n > 0", changed[SPEC["file"]])
        self.assertEqual(engine.apply_diff(MODULE, diff), changed[SPEC["file"]])
        self.assertEqual(mutations.ranked(files, set(), "boundary"), [])

    def test_spend_gate(self):
        with patch.dict(
            os.environ, {"MODEL_PROVIDER": "hosted", "ENABLE_HOSTED": "yes"}
        ):
            with self.assertRaises(ValueError):
                service.validate(dict(backend="wasi", sample="date", confirmed=False))
        with patch.dict(os.environ, {"MODEL_PROVIDER": "gguf", "GGUF_PATH": ""}):
            with self.assertRaisesRegex(ValueError, "GGUF_PATH"):
                model.plan("test", 2)

    @unittest.skipUnless(
        os.getenv("WASI_RUNTIME") == "package" or os.getenv("WASI_HOME"),
        "WASI runtime not configured",
    )
    def test_contract_in_real_wasi(self):
        files = source.contract_snapshot(
            {SPEC["file"]: MODULE, SPEC["cases"]: CASES}, SPEC
        )
        job = sandbox.Job()
        base = sandbox.wasi(files, [GUARD], job)
        self.assertEqual([r["ok"] for r in base], [False, True, True])
        candidate = mutations.ranked(files, {SPEC["file"]}, "boundary")[0][2]
        changed, diff = engine.patch(files, {SPEC["file"]}, candidate)
        rerun = {**files, SPEC["file"]: engine.apply_diff(MODULE, diff)}
        for snapshot in (changed, rerun):
            rows = sandbox.wasi(snapshot, [GUARD], job)
            self.assertEqual([r["name"] for r in rows], [r["name"] for r in base])
            self.assertTrue(all(r["ok"] for r in rows))
