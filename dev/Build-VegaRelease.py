"""Package the committed Vega clone without using dirty worktree files."""

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_ROOT = "Vega-2.0"
LFS_HEADER = b"version https://git-lfs.github.com/spec/v1\n"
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
EXCLUDED_PARTS = {
    ".git", ".vs", "__pycache__", "obj", "logs",
}
EXCLUDED_FILES = {
    "projectinfo.json", "credentials.json", "secrets.json",
    "implementation-plan.md", "diagnostic-tools-implementation-plan.md",
}


def is_release_input(name):
    """Keep local state, credentials, and working notes out of release payloads."""
    parts = PurePosixPath(name).parts
    if not parts:
        return False
    lower = [part.lower() for part in parts]
    return not (
        any(part in EXCLUDED_PARTS for part in lower)
        or lower[-1] in EXCLUDED_FILES
        or lower[-1] == ".env"
        or lower[-1].startswith(".env.")
        or lower[-1].endswith((".log", ".pyc", ".pyo", ".binlog", ".pfx", ".p12", ".key"))
    )


def verify_package(path, manifest):
    """Verify every archived payload byte against the committed manifest."""
    for name in manifest["files"]:
        parts = PurePosixPath(name).parts
        if (
            not parts or name != "/".join(parts) or "\\" in name or ":" in name
            or any(part in (".", "..", ARCHIVE_ROOT) for part in parts)
            or PurePosixPath(name).is_absolute()
        ):
            raise ValueError("Invalid manifest path: " + name)
    with zipfile.ZipFile(path) as archive:
        names = [entry.orig_filename for entry in archive.infolist()]
        expected = {
            ARCHIVE_ROOT + "/" + name
            for name in set(manifest["files"]) | {"VEGA-RELEASE.json"}
        }
        if len(names) != len(set(names)) or set(names) != expected:
            raise ValueError("Package file inventory does not match manifest")
        if json.loads(archive.read(ARCHIVE_ROOT + "/VEGA-RELEASE.json")) != manifest:
            raise ValueError("Embedded release manifest does not match")
        for name, digest in manifest["files"].items():
            if not is_release_input(name):
                raise ValueError("Non-release input in package: " + name)
            data = archive.read(ARCHIVE_ROOT + "/" + name)
            if data.startswith(LFS_HEADER):
                raise ValueError("Unresolved Git LFS pointer: " + name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError("Package checksum mismatch: " + name)


def build_release(output_dir, ref="HEAD", release=False):
    """Build and verify a rooted release or candidate from an exact Git commit."""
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
    suffix = "" if release else "-rc"
    package = output_dir / ("Vega-" + version + suffix + ".zip")
    checksum = package.with_suffix(".zip.sha256")
    manifest_path = output_dir / ("Vega-" + version + suffix + ".manifest.json")
    if any(path.exists() for path in (package, checksum, manifest_path)):
        raise FileExistsError("Release outputs already exist")
    manifest = {
        "product": "Project Vega",
        "version": version,
        "status": "release" if release else "release-candidate",
        "archive_root": ARCHIVE_ROOT,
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
                if not is_release_input(name):
                    continue
                if name.casefold() in seen:
                    raise ValueError("Case-insensitive path collision: " + name)
                seen.add(name.casefold())
                stream = archive.extractfile(entry)
                if stream is None:
                    raise ValueError("Missing archive content: " + name)
                with stream:
                    data = stream.read()
                if data.startswith(LFS_HEADER):
                    pointer = data.decode("ascii").splitlines()
                    oid = next(line[11:] for line in pointer if line.startswith("oid sha256:"))
                    size = int(next(line[5:] for line in pointer if line.startswith("size ")))
                    data = subprocess.check_output(
                        ["git", "lfs", "smudge", "--", name], input=data, cwd=ROOT
                    )
                    if len(data) != size or hashlib.sha256(data).hexdigest() != oid:
                        raise ValueError("Git LFS content verification failed: " + name)
                manifest["files"][name] = hashlib.sha256(data).hexdigest()
                output.writestr(ARCHIVE_ROOT + "/" + name, data)
            output.writestr(
                ARCHIVE_ROOT + "/VEGA-RELEASE.json",
                json.dumps(manifest, indent=2) + "\n"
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
    parser.add_argument("--release", action="store_true", help="Build a release instead of an RC")
    args = parser.parse_args()
    build_release(args.output_dir, args.ref, args.release)
