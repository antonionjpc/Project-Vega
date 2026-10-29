"""Checks for the exact-commit Vega package verifier."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import zipfile


SOURCE = Path(__file__).resolve().parents[1] / "dev" / "Build-VegaRelease.py"
SPEC = importlib.util.spec_from_file_location("vega_release", SOURCE)
RELEASE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RELEASE)


class ReleasePackageTests(unittest.TestCase):
    def test_inventory_and_checksums(self):
        data = b"committed runtime payload"
        manifest = {"files": {"bin/runtime.dll": hashlib.sha256(data).hexdigest()}}
        for variant in ("valid", "corrupt", "extra", "missing", "manifest"):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "candidate.zip"
                with zipfile.ZipFile(path, "w") as archive:
                    if variant != "missing":
                        archive.writestr(
                            "bin/runtime.dll",
                            b"modified" if variant == "corrupt" else data,
                        )
                    archive.writestr(
                        "VEGA-RELEASE.json",
                        json.dumps({} if variant == "manifest" else manifest),
                    )
                    if variant == "extra":
                        archive.writestr("private.env", b"not a release input")
                if variant == "valid":
                    RELEASE.verify_package(path, manifest)
                else:
                    with self.assertRaises(ValueError):
                        RELEASE.verify_package(path, manifest)

    def test_output_must_be_outside_checkout(self):
        with self.assertRaises(ValueError):
            RELEASE.build_release(RELEASE.ROOT / "release" / "artifacts")


if __name__ == "__main__":
    unittest.main()
