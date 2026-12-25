# Postcode Service Area Data

This repository will supply postcode coordinates to the Postcode Service Area WordPress plugin. Site owners will be able to download only the countries they serve and check distances locally.

**Status** — Initial setup. The processing scripts and automated releases are planned.

## Source files

[GeoNames](https://www.geonames.org/) publishes [postal code downloads](https://download.geonames.org/export/zip/) with WGS84 coordinates.

| Input                                                                         | Use                                                  |
| ----------------------------------------------------------------------------- | ---------------------------------------------------- |
| [allCountries.zip](https://download.geonames.org/export/zip/allCountries.zip) | Base dataset for supported countries and territories |
| [NL_full.csv.zip](https://download.geonames.org/export/zip/NL_full.csv.zip)   | Full Dutch postcodes                                 |
| [GB_full.csv.zip](https://download.geonames.org/export/zip/GB_full.csv.zip)   | Full UK postcodes                                    |
| [CA_full.csv.zip](https://download.geonames.org/export/zip/CA_full.csv.zip)   | Full Canadian postcodes                              |

For NL, GB and CA, the full files will replace the abbreviated entries in the base dataset.

## Planned releases

A monthly GitHub Actions workflow will publish the following assets through GitHub Releases.

- One gzip-compressed UTF-8 CSV per country, named by country code (e.g. `NL.csv.gz`)
- `manifest.json` listing the release version, available countries and file sizes
- `checksums.sha256` for verifying downloads

Each CSV will start with this header:

```csv
postcode,latitude,longitude
```

Read postcodes as strings to preserve leading zeros, spaces and letters. Coordinates represent approximate locations. A postcode near a service boundary may give a different result from an exact street address. Coverage and precision vary by country. See the [source notes](https://download.geonames.org/export/zip/readme.txt) for known limitations.

## Licensing and attribution

The [MIT License](LICENSE) covers the original code in this repository.

Postal data comes from [GeoNames](https://www.geonames.org/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Keep the source credit and license link with redistributed data and indicate any changes. Planned changes include selecting fields, splitting records by country and compressing the output.

Additional notice for the UK full postcode file, as published by GeoNames in 2026:

> Contains Royal Mail data Royal Mail copyright and database right 2026.
