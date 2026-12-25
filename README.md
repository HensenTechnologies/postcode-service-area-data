# Postcode Service Area Data

Download postcode coordinates by country for local distance checks in the Postcode Service Area WordPress plugin or your own application. Once imported, lookups work offline.

[Latest release](https://github.com/HensenTechnologies/postcode-service-area-data/releases/latest) · [Manifest](https://github.com/HensenTechnologies/postcode-service-area-data/releases/latest/download/manifest.json) · [Netherlands](https://github.com/HensenTechnologies/postcode-service-area-data/releases/latest/download/NL.csv.gz) · [Belgium](https://github.com/HensenTechnologies/postcode-service-area-data/releases/latest/download/BE.csv.gz)

## Download and verify one country

This Linux example uses curl, jq, sha256sum and gzip. Change `NL` to another country code listed in the manifest. The download uses the exact release tag from the manifest so a new release cannot change the file mid-update.

```bash
(
  set -eu
  country=NL
  base=https://github.com/HensenTechnologies/postcode-service-area-data/releases
  curl -fsSL "$base/latest/download/manifest.json" -o manifest.json
  version=$(jq -er '.version' manifest.json)
  file=$(jq -er --arg code "$country" '.countries[$code].file' manifest.json)
  hash=$(jq -er --arg code "$country" '.countries[$code].sha256' manifest.json)
  curl -fsSL "$base/download/$version/$file" -o "$file.part"
  printf '%s  %s\n' "$hash" "$file.part" | sha256sum --check -
  mv "$file.part" "$file"
  gzip -dc "$file" | sed -n '1,5p'
)
```

## Data format

Each `CC.csv.gz` archive contains a UTF-8 CSV with a header. Coordinates use WGS84 decimal degrees.

```csv
postcode,latitude,longitude
1011 AB,52.3778,4.9057
```

Store postcodes as text to preserve leading zeros. For lookups, uppercase the input, trim it and collapse repeated whitespace to one space. Preserve internal spaces and punctuation. A postcode can have multiple coordinate pairs, so allow multiple rows per postcode.

Coordinates are approximate. A radius check near a boundary may differ from one based on a street address. Some countries have partial postcode coverage. See the [GeoNames coverage notes](https://download.geonames.org/export/zip/readme.txt).

## Release metadata

The [first release](https://github.com/HensenTechnologies/postcode-service-area-data/releases/tag/2026.12.25-1.1) contains 4,692,890 rows across 125 countries and territories. Read current counts from `manifest.json`.

| Manifest field                                 | Meaning                                             |
| ---------------------------------------------- | --------------------------------------------------- |
| `schema_version`                               | Manifest format version, currently 1                |
| `version`                                      | GitHub release tag                                  |
| `country_count`, `total_rows`                  | Number of archives and data rows across the release |
| `countries.NL.file`                            | Archive name for the Netherlands                    |
| `countries.NL.size_bytes`, `countries.NL.rows` | Compressed size and row count excluding the header  |
| `countries.NL.sha256`                          | SHA-256 digest of the compressed file               |

Compare the digest with the last verified download to skip unchanged countries. Each release also includes `checksums.sha256` covering all archives and the manifest.

## Build locally

Run these commands from the repository root with Python 3.12. All scripts use the standard library.

```bash
python3 scripts/download.py
python3 scripts/process.py
python3 scripts/manifest.py
(cd data/processed && sha256sum --check checksums.sha256)
```

The downloader validates all four archives before replacing files in `data/raw/`. Processing selects the postcode and coordinate fields, skips invalid coordinates, removes duplicate rows and writes sorted country archives to `data/processed/`. The manifest script uses the UTC date by default. Pass `--version TAG` to specify a release tag.

## Publish a release

The [release workflow](.github/workflows/release.yml) is scheduled for 05:17 UTC on the first day of each month. To publish manually, open [GitHub Actions](https://github.com/HensenTechnologies/postcode-service-area-data/actions/workflows/release.yml), select **Run workflow** and choose `main`.

The workflow builds the data, verifies checksums and publishes a release tagged `YYYY.MM.DD-RUN.ATTEMPT`. Generated data stays out of Git.

## Source files

[GeoNames](https://www.geonames.org/) publishes [postal code downloads](https://download.geonames.org/export/zip/) with WGS84 coordinates.

| Input                                                                         | Use                                                  |
| ----------------------------------------------------------------------------- | ---------------------------------------------------- |
| [allCountries.zip](https://download.geonames.org/export/zip/allCountries.zip) | Base dataset for supported countries and territories |
| [NL_full.csv.zip](https://download.geonames.org/export/zip/NL_full.csv.zip)   | Full Dutch postcodes                                 |
| [GB_full.csv.zip](https://download.geonames.org/export/zip/GB_full.csv.zip)   | Full UK postcodes                                    |
| [CA_full.csv.zip](https://download.geonames.org/export/zip/CA_full.csv.zip)   | Full Canadian postcodes                              |

For NL, GB and CA, the full files replace the abbreviated entries in the base dataset.

## Licensing and attribution

The [MIT License](LICENSE) covers the original code in this repository.

Postal data comes from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the source credit and license link with redistributed data and indicate any changes. Changes include selecting fields, splitting records by country and compressing the output.

Additional notice for the UK full postcode file, as published by GeoNames in 2026:

> Contains Royal Mail data Royal Mail copyright and database right 2026.
