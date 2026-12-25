"""Download and validate the GeoNames postal archives using Python 3."""

import shutil
import sys
import time
from http.client import HTTPException
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

BASE_URL = "https://download.geonames.org/export/zip/"
FILES = ("allCountries.zip", "NL_full.csv.zip", "GB_full.csv.zip", "CA_full.csv.zip")
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"


def download(path):
    for attempt in range(3):
        try:
            print(f"Downloading {path.name}...", flush=True)

            with urlopen(BASE_URL + path.name, timeout=90) as response:
                with path.open("wb") as target:
                    shutil.copyfileobj(response, target, 1024 * 1024)

            with ZipFile(path) as archive:
                expected = path.name.split(".")[0] + ".txt"

                if (
                    expected not in archive.namelist()
                    or not archive.getinfo(expected).file_size
                ):
                    raise BadZipFile(f"Missing or empty {expected}")

                damaged = archive.testzip()

                if damaged is not None:
                    raise BadZipFile(f"Corrupt entry: {damaged}")

                print(f"Verified {path.name}: {', '.join(archive.namelist())}")

            return
        except (OSError, HTTPException, BadZipFile) as error:
            if attempt == 2:
                raise

            print(f"{error}. Retrying...", file=sys.stderr)
            time.sleep(2**attempt)


def main():
    RAW.mkdir(parents=True, exist_ok=True)

    # Keep the previous downloads until every new archive passes validation.
    with TemporaryDirectory(dir=RAW) as staging:
        for name in FILES:
            download(Path(staging) / name)
        for name in FILES:
            (Path(staging) / name).replace(RAW / name)

    print(f"Saved {len(FILES)} archives in {RAW}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, HTTPException, BadZipFile) as error:
        sys.exit(f"Download failed: {error}")
