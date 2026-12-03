
"""Generate a SHA-256 manifest from a Git release archive."""

import argparse
import hashlib
import io
import subprocess
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "MANIFEST.md"


def git_bytes(*args: str) -> bytes:
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT,
    )


def generate_manifest(version: str) -> int:
    # Create a Git tree from the current staged contents.
    tree = git_bytes("write-tree").decode("ascii").strip()

    # Export the staged tree using the release archive mechanism.
    archive_data = git_bytes("archive", "--format=zip", tree)

    lines = [
        "# MANIFEST",
        "",
        f"D2R Jamella Editor - D2RMM Edition {version}.",
        "",
        "Based on D2R Jamella Editor v1.0.1.",
        "D2RMM compatibility extensions by ZozekLab.",
        "",
        "SHA-256 hashes of files exported by git archive.",
        "MANIFEST.md itself is excluded.",
        "",
        "Hashes describe the release archive file contents.",
        "Local Git checkouts may use different line endings.",
        "",
        "Check a file on Windows with:",
        "",
        "    certutil -hashfile <file> SHA256",
        "",
        "| File | Bytes | SHA-256 |",
        "|---|---:|---|",
    ]

    count = 0

    with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
        files = sorted(
            entry.filename
            for entry in archive.infolist()
            if not entry.is_dir()
            and entry.filename != "MANIFEST.md"
        )

        for name in files:
            data = archive.read(name)
            digest = hashlib.sha256(data).hexdigest()

            lines.append(
                f"| `{name}` | {len(data)} | `{digest}` |"
            )

            count += 1

    MANIFEST.write_bytes(
        ("\n".join(lines) + "\n").encode("utf-8")
    )

    return count


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate the project release manifest."
    )

    parser.add_argument(
        "--version",
        required=True,
        help="Release version",
    )

    args = parser.parse_args()
    count = generate_manifest(args.version)

    print(f"Manifest generated successfully: {count} files.")


if __name__ == "__main__":
    main()
