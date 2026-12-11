"""Build a ZIP of the integration from the committed release tree."""

import argparse
import io
import json
import subprocess
import tarfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = Path("custom_components/ble_yc01")


def main() -> None:
    """Check the release version and archive the tracked component files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="Release tag, such as v1.7.1")
    parser.add_argument("output", type=Path, help="Output directory")
    args = parser.parse_args()

    archive = subprocess.check_output(
        ["git", "archive", "HEAD", COMPONENT.as_posix(), "LICENSE"], cwd=ROOT
    )

    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:") as source:
        manifest_path = (COMPONENT / "manifest.json").as_posix()
        manifest_file = source.extractfile(manifest_path)
        if manifest_file is None:
            parser.error("The committed integration manifest is missing")
        version = json.load(manifest_file)["version"]
        if args.tag != f"v{version}":
            parser.error(
                f"Release tag {args.tag} must match manifest version {version}"
            )

        args.output.mkdir(parents=True, exist_ok=True)
        output = args.output / "ble_yc01.zip"
        with ZipFile(output, "w") as package:
            for member in source.getmembers():
                if not member.isfile():
                    continue
                path = Path(member.name)
                relative = (
                    path if path == Path("LICENSE") else path.relative_to(COMPONENT)
                )
                content = source.extractfile(member)
                assert content is not None
                package.writestr(
                    ZipInfo(relative.as_posix()), content.read(), ZIP_DEFLATED
                )
    print(output)


if __name__ == "__main__":
    main()
