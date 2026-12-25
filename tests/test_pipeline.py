"""Offline regression tests for the GeoNames release pipeline."""

import gzip
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import BadZipFile, ZipFile

from scripts import download, manifest, process


def row(code, postcode, lat="52", lon="4"):
    return "\t".join([code, postcode] + [""] * 7 + [lat, lon, "6"]) + "\n"


class PipelineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.raw = self.root / "raw"
        self.out = self.root / "processed"
        self.sources = {"allCountries": row("BE", "0012")}

        for code, postcode in {
            "NL": " 1011  ab ",
            "CA": "A1A 1A1",
            "GB": "SW1A 1AA",
        }.items():
            self.sources["allCountries"] += row(code, postcode.strip().split()[0])
            self.sources[code + "_full"] = row(code, postcode)

        for obj, key, value in [
            (download, "RAW", self.raw),
            (process, "DATA", self.root),
            (download.time, "sleep", lambda seconds: None),
            (download, "urlopen", self.fetch),
        ]:
            replacement = patch.object(obj, key, value)
            replacement.start()
            self.addCleanup(replacement.stop)

    def fetch(self, url, timeout):
        name = Path(url).name.split(".")[0]
        stream = io.BytesIO()

        with ZipFile(stream, "w") as archive:
            archive.writestr(name + ".txt", self.sources[name])

        stream.seek(0)
        return stream

    def build(self):
        download.main()
        process.main()

    def records(self, code):
        with gzip.open(self.out / f"{code}.csv.gz", "rt", encoding="utf8") as data:
            self.assertEqual(next(data).strip(), "postcode,latitude,longitude")
            return data.read().splitlines()

    def test_full_codes_replace_prefixes(self):
        self.build()
        self.assertEqual(self.records("NL"), ["1011 AB,52,4"])
        self.assertEqual(self.records("CA"), ["A1A 1A1,52,4"])
        self.assertEqual(self.records("GB"), ["SW1A 1AA,52,4"])

    def test_duplicate_rows_and_distinct_locations(self):
        self.sources["allCountries"] += row("BE", "0012") + row("BE", "0012", "51")
        self.build()
        self.assertEqual(self.records("BE"), ["0012,51,4", "0012,52,4"])

    def test_invalid_coordinates(self):
        for lat, lon in [("91", "0"), ("0", "-181"), ("NaN", "4"), ("", "4")]:
            self.sources["allCountries"] += row("BE", "9999", lat, lon)

        self.build()
        self.assertEqual(self.records("BE"), ["0012,52,4"])

    def test_failed_download_preserves_previous_files(self):
        download.main()
        before = {p.name: p.read_bytes() for p in self.raw.iterdir()}
        self.sources["allCountries"] += row("BE", "1000")
        self.sources["CA_full"] = ""

        with self.assertRaises(BadZipFile):
            download.main()

        self.assertEqual(before, {p.name: p.read_bytes() for p in self.raw.iterdir()})

    def test_malformed_input_preserves_output(self):
        self.build()
        self.sources["allCountries"] = "broken\n"
        download.main()

        with self.assertRaises(ValueError):
            process.main()

        self.assertEqual(self.records("BE"), ["0012,52,4"])

    def test_reproducible_archives(self):
        self.build()
        before = {p.name: p.read_bytes() for p in self.out.iterdir()}
        process.main()
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.out.iterdir()})

    def test_manifest_and_checksums(self):
        self.build()
        manifest.build(self.out, "test-1")
        data = json.loads((self.out / "manifest.json").read_bytes())
        self.assertEqual(
            (data["version"], data["country_count"], data["total_rows"]),
            ("test-1", 4, 4),
        )

        expected = {}
        for code in ("NL", "CA", "GB", "BE"):
            path = self.out / f"{code}.csv.gz"
            expected[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            info = data["countries"][code]
            self.assertEqual(info["sha256"], expected[path.name])
            self.assertEqual(info["size_bytes"], path.stat().st_size)

        expected["manifest.json"] = hashlib.sha256(
            (self.out / "manifest.json").read_bytes()
        ).hexdigest()

        lines = (self.out / "checksums.sha256").read_text().splitlines()
        self.assertCountEqual(
            lines, [f"{value}  {key}" for key, value in expected.items()]
        )

    def test_missing_archives(self):
        with self.assertRaises(SystemExit):
            manifest.build(self.out, "test")

    def test_corrupt_archive(self):
        self.build()
        (self.out / "NL.csv.gz").write_bytes(b"broken")

        with self.assertRaises(gzip.BadGzipFile):
            manifest.build(self.out, "test")


if __name__ == "__main__":
    unittest.main()
