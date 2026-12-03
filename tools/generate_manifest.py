
"""Generate a SHA-256 manifest of Git-indexed project files."""

import argparse
import hashlib
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "MANIFEST.md"


def git_bytes(*args: str) -> bytes:
    return subprocess.check_output(
        ["git", *args],
        cwd=ROOT,
    )


def tracked_files() -> list[str]:
    result = git_bytes("ls-files", "-z")

    return sorted(
        {
            name.decode("utf-8")
            for name in result.split(b"\0")
            if name
        }
    )


def read_index_file(name: str) -> bytes:
    """Read the exact staged file bytes without line-ending conversion."""
    return git_bytes("cat-file", "blob", f":{name}")


def generate_manifest(version: str) -> int:
    lines = [
        "# MANIFEST",
        "",
        f"D2R Jamella Editor - D2RMM Edition {version}.",
        "",
        "Based on D2R Jamella Editor v1.0.1.",
        "D2RMM compatibility extensions by ZozekLab.",
        "",
        "SHA-256 hashes of files stored in the Git index.",
        "MANIFEST.md itself is excluded.",
        "",
        "Hashes describe the canonical Git file contents.",
        "Local checkout line-ending conversion may affect text file hashes.",
        "The release archive must be verified separately.",
        "",
        "Check a file on Windows with:",
        "",
        "    certutil -hashfile <file> SHA256",
        "",
        "| File | Bytes | SHA-256 |",
        "|---|---:|---|",
    ]

    count = 0

    for name in tracked_files():
        if name == "MANIFEST.md":
            continue

        data = read_index_file(name)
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
