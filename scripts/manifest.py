"""Generate release metadata for processed GeoNames country archives."""

import argparse
import gzip
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "processed"


def digest(path):
    sha = hashlib.sha256()

    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)

    return sha.hexdigest()


def build(folder, version):
    files = sorted(folder.glob("[A-Z][A-Z].csv.gz"))

    if not files:
        raise SystemExit(
            "No country archives found. Run python3 scripts/process.py first."
        )

    countries = {}
    checks = []
    total = 0

    for index, path in enumerate(files, 1):
        print(f"[{index}/{len(files)}] Checking {path.name}", flush=True)

        with gzip.open(path, "rb") as stream:
            if stream.readline().strip() != b"postcode,latitude,longitude":
                raise ValueError(f"Unexpected header in {path.name}")

            rows = sum(1 for line in stream if line.strip())

        if not rows:
            raise ValueError(f"No records in {path.name}")

        sha = digest(path)
        checks.append(f"{sha}  {path.name}")

        countries[path.name[:2]] = {
            "file": path.name,
            "size_bytes": path.stat().st_size,
            "rows": rows,
            "sha256": sha,
        }

        total += rows

    data = {
        "schema_version": 1,
        "version": version,
        "source": "https://download.geonames.org/export/zip/",
        "license": "https://creativecommons.org/licenses/by/4.0/",
        "country_count": len(files),
        "total_rows": total,
        "countries": countries,
    }

    with TemporaryDirectory(dir=folder) as temp:
        manifest = Path(temp) / "manifest.json"
        manifest.write_bytes((json.dumps(data, indent=2) + "\n").encode())
        checks.append(f"{digest(manifest)}  manifest.json")
        checksum = Path(temp) / "checksums.sha256"
        checksum.write_bytes(("\n".join(checks) + "\n").encode())

        for path in (manifest, checksum):
            path.replace(folder / path.name)

    print(
        f"Version {version}: {len(files)} archives, {total:,} rows. Saved metadata in {folder}"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--version",
        default=datetime.now(timezone.utc).strftime("%Y.%m.%d"),
        help="Release tag (defaults to today's UTC date)",
    )

    build(OUTPUT, parser.parse_args().version)
