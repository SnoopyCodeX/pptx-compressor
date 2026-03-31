import argparse
import re
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONSTANTS_FILE = ROOT / "src" / "constants" / "__init__.py"
ISS_FILE = ROOT / "installer.iss"


def parse_semver(value: str) -> tuple[int, int, int]:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", value.strip())
    if not match:
        raise ValueError(f"Invalid version '{value}'. Expected format: MAJOR.MINOR.PATCH (e.g. 1.2.3)")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def format_semver(parts: tuple[int, int, int]) -> str:
    return f"{parts[0]}.{parts[1]}.{parts[2]}"


def bump_parts(parts: tuple[int, int, int], bump_type: str) -> tuple[int, int, int]:
    major, minor, patch = parts
    if bump_type == "major":
        return major + 1, 0, 0
    if bump_type == "minor":
        return major, minor + 1, 0
    if bump_type == "patch":
        return major, minor, patch + 1
    raise ValueError(f"Unsupported bump type: {bump_type}")


def read_constants_version(text: str) -> str:
    match = re.search(r'(?m)^\s*APP_VERSION\s*=\s*"(.+?)"\s*$', text)
    if not match:
        raise RuntimeError("Could not find APP_VERSION in src/constants/__init__.py")
    return match.group(1).strip()


def read_iss_version(text: str) -> str:
    match = re.search(r"(?m)^\s*AppVersion\s*=\s*(.+?)\s*$", text)
    if not match:
        raise RuntimeError("Could not find AppVersion in installer.iss")
    return match.group(1).strip()


def replace_constants_version(text: str, new_version: str) -> str:
    updated, count = re.subn(
        r'(?m)^(\s*APP_VERSION\s*=\s*")(.+?)("\s*)$',
        rf"\g<1>{new_version}\g<3>",
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError("Failed to update APP_VERSION in src/constants/__init__.py")
    return updated


def replace_iss_version(text: str, new_version: str) -> str:
    updated, count = re.subn(
        r"(?m)^(\s*AppVersion\s*=\s*)(.+?)(\s*)$",
        rf"\g<1>{new_version}\g<3>",
        text,
        count=1,
    )
    if count != 1:
        raise RuntimeError("Failed to update AppVersion in installer.iss")
    return updated


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Bump project version in both src/constants/__init__.py and installer.iss."
    )
    parser.add_argument(
        "target",
        help="Either an explicit version (e.g. 1.2.3) or a bump type: patch | minor | major",
    )
    args = parser.parse_args()

    constants_text = CONSTANTS_FILE.read_text(encoding="utf-8")
    iss_text = ISS_FILE.read_text(encoding="utf-8")

    constants_version = read_constants_version(constants_text)
    iss_version = read_iss_version(iss_text)
    if constants_version != iss_version:
        raise RuntimeError(
            "Current versions are out of sync.\n"
            f"  src/constants/__init__.py: {constants_version}\n"
            f"  installer.iss: {iss_version}\n"
            "Please align them manually first."
        )

    current_parts = parse_semver(constants_version)
    target = args.target.strip().lower()

    if target in {"patch", "minor", "major"}:
        new_version = format_semver(bump_parts(current_parts, target))
    else:
        new_version = format_semver(parse_semver(args.target))

    if new_version == constants_version:
        print(f"Version unchanged: {new_version}")
        return 0

    updated_constants = replace_constants_version(constants_text, new_version)
    updated_iss = replace_iss_version(iss_text, new_version)

    CONSTANTS_FILE.write_text(updated_constants, encoding="utf-8")
    ISS_FILE.write_text(updated_iss, encoding="utf-8")

    print(f"Bumped version: {constants_version} -> {new_version}")
    print(f"Updated: {CONSTANTS_FILE}")
    print(f"Updated: {ISS_FILE}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1)
