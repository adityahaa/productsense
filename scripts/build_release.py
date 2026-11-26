"""Build the application ZIP from the reviewed list, or check it without writing."""
import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = ROOT / "ProductSense-reviewed-app-source.zip"


def release_files():
    files = {}
    for name in (ROOT / "scripts/release-files.txt").read_text(encoding="utf-8").splitlines():
        path = ROOT / name
        if not path.resolve().is_relative_to(ROOT) or name in files:
            raise ValueError(f"Invalid release path: {name}")
        # Keep the download identical across Windows and Unix checkouts.
        data = path.read_bytes()
        if path.suffix != ".png" and name != "benchmarks/decision_v2/pilot.json":
            data = data.replace(b"\r\n", b"\n")
        files[name] = data.replace(b"\n", b"\r\n") if name.endswith(".cmd") else data
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = release_files()
    if args.check:
        with ZipFile(ARCHIVE) as archive:
            if sorted(archive.namelist()) != sorted(files):
                raise SystemExit("Archive file list differs from the release list.")
            for name, data in files.items():
                if archive.read(name) != data:
                    raise SystemExit(f"Rebuild the release ZIP: {name} has changed.")
    else:
        # Replace the previous ZIP only after every entry has been written.
        temporary = ARCHIVE.with_suffix(".zip.tmp")
        with ZipFile(temporary, "w") as archive:
            for name, data in sorted(files.items()):
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, data, compress_type=ZIP_DEFLATED)
        temporary.replace(ARCHIVE)
    print(f"{len(files)} application files {'verified' if args.check else 'packaged'}.")


if __name__ == "__main__":
    main()
