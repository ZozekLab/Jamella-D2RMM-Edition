
"""Generate a SHA-256 manifest of Git-tracked project files."""

import argparse
import hashlib
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "MANIFEST.md"


def tracked_files() -> list[str]:
    result = subprocess.check_output(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
    )

    return sorted(
        {
            name.decode("utf-8")
            for name in result.split(b"\0")
            if name
        }
    )


def generate_manifest(version: str) -> int:
    lines = [
        "# MANIFEST",
        "",
        f"D2R Jamella Editor - D2RMM Edition {version}.",
        "",
        "Based on D2R Jamella Editor v1.0.1.",
        "D2RMM compatibility extensions by ZozekLab.",
        "",
        "SHA-256 hashes of Git-tracked files.",
        "MANIFEST.md itself is excluded.",
        "",
        "Hashes describe the files in the release working tree.",
        "Git line-ending conversion may affect text file hashes.",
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

        path = ROOT / name

        if not path.is_file() or path.is_symlink():
            raise RuntimeError(f"Invalid or missing tracked file: {name}")

        data = path.read_bytes()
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
