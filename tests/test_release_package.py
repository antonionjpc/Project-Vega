"""Checks for the exact-commit Vega package verifier."""

import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile


SOURCE = Path(__file__).resolve().parents[1] / "dev" / "Build-VegaRelease.py"
SPEC = importlib.util.spec_from_file_location("vega_release", SOURCE)
RELEASE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RELEASE)


class ReleasePackageTests(unittest.TestCase):
    def test_local_files_remain_ignored_after_directory_allowlists(self):
        root = SOURCE.parents[1]
        for name in (
            "deploy/deploy.log", "deploy/logs/deploy_new.log",
            "dev/new/obj/project.assets.json",
            "docs/patch-V7.x/implementation-plan.md",
            "docs/patch-V7.x/diagnostic-tools-implementation-plan.md",
            "todo/example/ProjectInfo.json",
        ):
            with self.subTest(name=name):
                result = subprocess.run(
                    ["git", "check-ignore", "--no-index", "--", name],
                    cwd=root, capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_release_hygiene_exclusions_preserve_runtime_dependencies(self):
        for name in (
            "extensions/ProjectInfo.json", "docs/patch-V7.x/implementation-plan.md",
            "docs/patch-V7.x/diagnostic-tools-implementation-plan.md",
            "bin/obj/project.assets.json", "extensions/__pycache__/script.pyc",
            "docs/logs/deploy.log", "extensions/.env", "extensions/.env.local",
            "extensions/credentials.json", "extensions/secrets.json",
            "extensions/.env", "bin/signing.pfx", "",
        ):
            with self.subTest(name=name):
                self.assertFalse(RELEASE.is_release_input(name))
        for name in (
            "bin/runtime.dll", "site-packages/certifi/cacert.pem",
            "pyrevitlib/pyrevit/agent/skills/modeling/SKILL.md",
            "docs/patch-V7.x/vega-2.0-release.md",
        ):
            with self.subTest(name=name):
                self.assertTrue(RELEASE.is_release_input(name))

    def test_inventory_and_checksums(self):
        data = b"committed runtime payload"
        manifest = {"files": {"bin/runtime.dll": hashlib.sha256(data).hexdigest()}}
        for variant in ("valid", "corrupt", "extra", "missing", "manifest"):
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "candidate.zip"
                with zipfile.ZipFile(path, "w") as archive:
                    if variant != "missing":
                        archive.writestr(
                            "Vega-2.0/bin/runtime.dll",
                            b"modified" if variant == "corrupt" else data,
                        )
                    archive.writestr(
                        "Vega-2.0/VEGA-RELEASE.json",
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

    def test_rejects_flat_double_nested_and_unsafe_layouts(self):
        for name in (
            "bin/runtime.dll", "Vega-2.0/Vega-2.0/bin/runtime.dll",
            "Vega-2.0/../runtime.dll", "/Vega-2.0/runtime.dll",
            "Vega-2.0\\bin\\runtime.dll",
        ):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                manifest = {"files": {"bin/runtime.dll": hashlib.sha256(b"x").hexdigest()}}
                path = Path(temp) / "bad.zip"
                with zipfile.ZipFile(path, "w") as archive:
                    entry = zipfile.ZipInfo()
                    entry.filename = name
                    archive.writestr(entry, b"x")
                    archive.writestr("Vega-2.0/VEGA-RELEASE.json", json.dumps(manifest))
                with self.assertRaises(ValueError):
                    RELEASE.verify_package(path, manifest)

    def test_rejects_unsafe_manifest_and_unresolved_lfs(self):
        for name, data in (
            ("../runtime.dll", b"x"),
            ("Vega-2.0/runtime.dll", b"x"),
            ("bin/runtime.dll", RELEASE.LFS_HEADER + b"oid sha256:missing\n"),
        ):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                manifest = {"files": {name: hashlib.sha256(data).hexdigest()}}
                path = Path(temp) / "bad.zip"
                with zipfile.ZipFile(path, "w") as archive:
                    archive.writestr("Vega-2.0/" + name, data)
                    archive.writestr("Vega-2.0/VEGA-RELEASE.json", json.dumps(manifest))
                with self.assertRaises(ValueError):
                    RELEASE.verify_package(path, manifest)

    def test_build_and_extract_exact_committed_release_and_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "source"
            repo.mkdir()
            subprocess.run(["git", "init", "--quiet", str(repo)], check=True)
            version = repo / "deploy" / "install" / "version.txt"
            version.parent.mkdir(parents=True)
            version.write_text("2.0.0\n", encoding="ascii")
            release_inputs = {
                "bin/runtime.dll": b"\x00committed binary\xff",
                "bin/obj/project.assets.json": b"generated build state",
                "bin/logs/deploy.log": b"local log",
                "bin/signing.pfx": b"private signing material",
                "extensions/ProjectInfo.json": b"local project identifiers",
                "extensions/credentials.json": b"local credentials",
                "extensions/secrets.json": b"local secrets",
                "extensions/.env": b"local environment",
                "extensions/.env.local": b"local environment",
                "docs/patch-V7.x/implementation-plan.md": b"working notes",
                "site-packages/certifi/cacert.pem": b"CA bundle",
                "pyrevitlib/pyrevit/agent/skills/modeling/SKILL.md": b"runtime skill",
            }
            for relative_path, data in release_inputs.items():
                path = repo / relative_path
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            binary = repo / "bin" / "runtime.dll"
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(
                ["git", "-c", "user.name=Release Test", "-c",
                 "user.email=release@example.invalid", "-c", "commit.gpgsign=false",
                 "commit", "--quiet", "-m", "fixture"],
                cwd=repo, check=True,
            )
            binary.write_bytes(b"dirty worktree data")
            with patch.object(RELEASE, "ROOT", repo), patch.object(
                RELEASE,
                "PAYLOAD",
                (
                    "bin", "extensions", "docs", "site-packages", "pyrevitlib",
                    "deploy/install/version.txt",
                ),
            ):
                for is_release in (False, True):
                    package = RELEASE.build_release(
                        Path(temp) / ("release" if is_release else "candidate"),
                        release=is_release,
                    )
                    self.assertEqual(
                        package.name,
                        "Vega-2.0.0.zip" if is_release else "Vega-2.0.0-rc.zip",
                    )
                    extracted = package.parent / "extracted"
                    with zipfile.ZipFile(package) as archive:
                        manifest = json.loads(
                            archive.read("Vega-2.0/VEGA-RELEASE.json")
                        )
                        archive.extractall(extracted)
                    self.assertEqual(
                        [path.name for path in extracted.iterdir()], ["Vega-2.0"]
                    )
                    packaged_files = set(manifest["files"])
                    self.assertTrue({
                        "bin/runtime.dll",
                        "site-packages/certifi/cacert.pem",
                        "pyrevitlib/pyrevit/agent/skills/modeling/SKILL.md",
                    }.issubset(packaged_files))
                    self.assertTrue({
                        "bin/obj/project.assets.json",
                        "bin/logs/deploy.log",
                        "bin/signing.pfx",
                        "extensions/ProjectInfo.json",
                        "extensions/credentials.json",
                        "extensions/secrets.json",
                        "extensions/.env",
                        "extensions/.env.local",
                        "docs/patch-V7.x/implementation-plan.md",
                    }.isdisjoint(packaged_files))
                    package_root = extracted / "Vega-2.0"
                    self.assertEqual(
                        (package_root / "bin" / "runtime.dll").read_bytes(),
                        b"\x00committed binary\xff",
                    )
                    ca_bundle = package_root / "site-packages" / "certifi" / "cacert.pem"
                    self.assertEqual(ca_bundle.read_bytes(), b"CA bundle")
                    skill = (
                        package_root / "pyrevitlib" / "pyrevit" / "agent"
                        / "skills" / "modeling" / "SKILL.md"
                    )
                    self.assertEqual(skill.read_bytes(), b"runtime skill")


if __name__ == "__main__":
    unittest.main()
