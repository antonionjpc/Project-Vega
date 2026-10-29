"""Package the committed Vega clone without using dirty worktree files."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PAYLOAD = (
    "bin",
    "pyrevitlib",
    "site-packages",
    "extensions",
    "docs",
    "licenses",
    "pyRevitfile",
    "version",
    "release/version",
    "deploy/install/version.txt",
    "LICENSE.txt",
    "LICENSE.rtf",
)


def verify_package(path, manifest):
    """Verify every archived payload byte against the committed manifest."""
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        expected = set(manifest["files"]) | {"VEGA-RELEASE.json"}
        if len(names) != len(set(names)) or set(names) != expected:
            raise ValueError("Package file inventory does not match manifest")
        if json.loads(archive.read("VEGA-RELEASE.json")) != manifest:
            raise ValueError("Embedded release manifest does not match")
        for name, digest in manifest["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != digest:
                raise ValueError("Package checksum mismatch: " + name)


def build_release(output_dir, ref="HEAD"):
    """Build and verify a release candidate from an exact Git commit."""
    output_dir = Path(output_dir).resolve()
    if output_dir == ROOT or ROOT in output_dir.parents:
        raise ValueError("Release output must be outside the source checkout")
    commit = subprocess.check_output(
        ["git", "rev-parse", "--verify", ref + "^{commit}"], cwd=ROOT, text=True
    ).strip()
    version = subprocess.check_output(
        ["git", "show", commit + ":deploy/install/version.txt"],
        cwd=ROOT,
        text=True,
    ).strip()
    version_parts = version.split(".")
    if len(version_parts) != 3 or not all(
        part.isdigit() for part in version_parts
    ):
        raise ValueError("Invalid committed Vega version: " + version)
    output_dir.mkdir(parents=True, exist_ok=True)
    package = output_dir / ("Vega-" + version + "-rc.zip")
    checksum = package.with_suffix(".zip.sha256")
    manifest_path = output_dir / ("Vega-" + version + "-rc.manifest.json")
    if any(path.exists() for path in (package, checksum, manifest_path)):
        raise FileExistsError("Release outputs already exist")
    manifest = {
        "product": "Project Vega",
        "version": version,
        "status": "release-candidate",
        "commit": commit,
        "files": {},
    }
    with tempfile.TemporaryDirectory(prefix="VegaPackage-") as temporary:
        source = Path(temporary) / "source.tar"
        subprocess.run(
            ["git", "archive", "--format=tar", "--output=" + str(source), commit]
            + list(PAYLOAD),
            cwd=ROOT,
            check=True,
        )
        with tarfile.open(source) as archive, zipfile.ZipFile(
            package, "x", compression=zipfile.ZIP_DEFLATED
        ) as output:
            seen = set()
            for entry in archive:
                if entry.isdir():
                    continue
                if not entry.isfile():
                    raise ValueError("Unsupported archive entry: " + entry.name)
                name = entry.name
                if name.casefold() in seen:
                    raise ValueError("Case-insensitive path collision: " + name)
                seen.add(name.casefold())
                stream = archive.extractfile(entry)
                if stream is None:
                    raise ValueError("Missing archive content: " + name)
                with stream:
                    data = stream.read()
                manifest["files"][name] = hashlib.sha256(data).hexdigest()
                output.writestr(name, data)
            output.writestr(
                "VEGA-RELEASE.json", json.dumps(manifest, indent=2) + "\n"
            )
    verify_package(package, manifest)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    hasher = hashlib.sha256()
    with package.open("rb") as stream:
        while True:
            chunk = stream.read(1024 * 1024)
            if not chunk:
                break
            hasher.update(chunk)
    digest = hasher.hexdigest()
    checksum.write_text(digest + "  " + package.name + "\n", encoding="ascii")
    print(json.dumps({
        "package": str(package),
        "commit": commit,
        "files": len(manifest["files"]),
        "sha256": digest,
    }, indent=2))
    return package


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--ref", default="HEAD")
    args = parser.parse_args()
    build_release(args.output_dir, args.ref)
