"""Build country CSVs from GeoNames archives. Requires Python 3.9+."""

import csv
import gzip
import io
import re
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

DATA = Path(__file__).resolve().parents[1] / "data"
FULL = ("CA", "GB", "NL")


def split(work):
    handles = {}
    skipped = Counter()
    sources = {"allCountries.zip": None, **{f"{c}_full.csv.zip": c for c in FULL}}

    with ExitStack() as stack:
        for name, country in sources.items():
            print(f"Reading {name}...", flush=True)
            member = name.split(".")[0] + ".txt"

            with ZipFile(DATA / "raw" / name) as archive, archive.open(
                member
            ) as stream:
                for number, line in enumerate(
                    io.TextIOWrapper(stream, encoding="utf-8-sig"), 1
                ):
                    if number % 100000 == 0:
                        print(f"  {number:,} lines read", flush=True)

                    fields = line.rstrip("\r\n").split("\t")
                    code = fields[0]

                    if (
                        len(fields) != 12
                        or not re.fullmatch("[A-Z]{2}", code)
                        or (country and country != code)
                    ):
                        raise ValueError(f"Unexpected record in {name}, line {number}")

                    if not country and code in FULL:
                        continue

                    postcode = " ".join(fields[1].upper().split())
                    lat, lon = fields[9].strip(), fields[10].strip()

                    try:
                        valid = -90 <= float(lat) <= 90 and -180 <= float(lon) <= 180
                    except ValueError:
                        valid = False

                    if not postcode or not valid:
                        skipped[code] += 1
                        continue

                    if code not in handles:
                        handles[code] = stack.enter_context(
                            (work / code).open("w", encoding="utf8")
                        )

                    handles[code].write(f"{postcode}\t{lat}\t{lon}\n")

    if not set(FULL) < set(handles):
        raise ValueError("Missing or empty input dataset")

    print("Skipped invalid rows:", dict(skipped))
    return sorted(handles)


def compress(work, code):
    # Keep distinct locations for a shared postcode. Sort for reproducible output.
    with (work / code).open(encoding="utf8") as source:
        rows = sorted(set(source))

    with gzip.GzipFile(
        filename=str(work / f"{code}.csv.gz"), mode="wb", compresslevel=6, mtime=0
    ) as compressed:
        with io.TextIOWrapper(compressed, encoding="utf8", newline="") as output:
            writer = csv.writer(output, lineterminator="\n")
            writer.writerow(("postcode", "latitude", "longitude"))
            writer.writerows(row.rstrip("\n").split("\t") for row in rows)

    return len(rows)


def main():
    destination = DATA / "processed"
    destination.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(dir=DATA) as directory:
        work = Path(directory)
        codes = split(work)
        count = 0

        for index, code in enumerate(codes, 1):
            print(f"[{index}/{len(codes)}] Compressing {code}...", flush=True)
            count += compress(work, code)

        for path in work.glob("*.csv.gz"):
            path.replace(destination / path.name)

        for path in destination.glob("[A-Z][A-Z].csv.gz"):
            if path.name[:2] not in codes:
                path.unlink()
    print(
        f"Written {count:,} rows across {len(codes)} countries and territories to {destination}"
    )


if __name__ == "__main__":
    main()
