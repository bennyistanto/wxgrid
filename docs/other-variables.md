# Other weather variables: plan

Next stage after the rainfall release: find, read and check daily station data for the other weather
variables (temperature, humidity, wind, sunshine, evaporation, radiation, pressure), with the same rules as
rainfall: values as observed, flagged not deleted, one site per gauge, every decision measured.

## Already in the build

The `bmkg_xlsx`, `ghcnd`, `asean_comp`, `agro`, `fklim_sumatera` and `larantuka` readers keep the other
elements their sources carry. Inventory of the current build
(`tools/inventory_variables.py`, F80):

| Variable | Series | Merged sites | Merged values | Period | Sources (series) |
|---|---|---|---|---|---|
| TG mean temperature | 395 | 216 | 2,134,520 | 1942-2026 | bmkg_xlsx 180, ghcnd 120, asean_comp 51, agro 29, fklim_sumatera 14, larantuka 1 |
| TX maximum temperature | 411 | 214 | 2,126,190 | 1944-2026 | bmkg_xlsx 180, ghcnd 137, asean_comp 50, agro 29, fklim_sumatera 14, larantuka 1 |
| TN minimum temperature | 412 | 218 | 2,079,165 | 1944-2026 | bmkg_xlsx 180, ghcnd 137, asean_comp 51, agro 29, fklim_sumatera 14, larantuka 1 |
| HU mean relative humidity | 273 | 213 | 1,806,712 | 1973-2021 | bmkg_xlsx 180, asean_comp 51, agro 27, fklim_sumatera 14, larantuka 1 |
| FG mean wind speed | 196 | 188 | 1,647,794 | 1973-2021 | bmkg_xlsx 180, agro 15, larantuka 1 |
| DD prevailing wind direction | 180 | 173 | 1,609,441 | 1980-2021 | bmkg_xlsx 180 |
| SS sunshine duration | 194 | 181 | 1,592,692 | 1973-2021 | bmkg_xlsx 180, agro 14 |
| FX maximum wind speed | 180 | 172 | 1,591,381 | 1980-2021 | bmkg_xlsx 180 |
| DX direction at maximum wind | 180 | 172 | 1,586,451 | 1980-2021 | bmkg_xlsx 180 |
| HU07, HU13, HU18 humidity at fixed hours | 28, 28, 3 | 28, 28, 3 | 173,301 | 1973-2002 | agro, fklim_sumatera |
| RA global radiation | 21 | 21 | 65,567 | 1973-1994 | agro 21 |
| EV evaporation | 20 | 20 | 43,491 | 1973-1995 | agro 20 |
| HUX, HUN daily maximum and minimum humidity | 17, 17 | 17, 17 | 83,471 | 1973-1996 | agro 16, larantuka 1 |
| PP station pressure | 14 | 14 | 34,950 | 1990-2002 | fklim_sumatera 14 |
| SSP sunshine, percent of possible | 14 | 14 | 14,403 | 1973-1996 | agro 13, larantuka 1 |

These have not had the rainfall checks: no variable-specific QC, no overlap test tuned to the element, and
no day-convention check (the IMERG and CPC day-label references are rainfall only).

## Sources to find or read

Inventory 2026-11-26 (`tools/inventory_other_sources.py`, F81). "New days" are station-days on which the
build's merged series at the same site (matched by WMO number, or by SACA&D station number) has no value for
that element; for the sub-daily sources the comparison is with daily mean temperature (TG).

| Source | Elements | Indonesian stations | Station-days | New days | Period | Form |
|---|---|---|---|---|---|---|
| SACA&D 2013 blends (`sacad_bigc/SACA_blend_tg/tn/tx.zip`) | TG, TN, TX | 1 (Jakarta, Batavia observatory; SACA&D 180) | 37,530 per element | 36,654 TG, 37,164 TN, 37,050 TX | 1866-1980 | daily |
| SYNOP sheets (`CH_IND/synop96xxx.xls`) | air and dew-point temperature, wind, pressure, visibility, cloud, rain | 23 | 58,384 | 7,341 | 1992-2002 | sub-daily reports (hour column HH, UTC [to verify]) |
| CMSS decoded SYNOP (`CMSSData.mdb`) | air and dew-point temperature, wind, pressure, visibility; max / min temperature never filled | 121 | 32,863 | 5,667 | 2003-08 to 2004-12 | sub-daily reports |
| FDRS fire-danger input (`DATA_FDRS ... .mdb`) | temperature, humidity, wind at 12 LST; 24 h rain to 00 UTC | 138 | 95,258 | 19,512 | 2002-2005 | one noon value per day, not a daily statistic |
| Baranangsiang climate station (`rini/Data Stasiun Klimatologi Baranangsiang.xls`) | TX, TN, temperature and humidity at 07:30, 13:30, 17:30, rain | 1 (no WMO number) | 1,596 | not measured (no site match) | 2000-08 to 2005 | daily |
| PU SIHKA climatology posts (catalogue 2026-11-25) | temperature max / min / mean, humidity, wind, sunshine, evaporation, pan water temperature, radiation | 22-28 per element | 27-32 post-years per main element | not measured (not downloaded) | 2024-2025 | daily [to verify] |
| SACA&D custom blends (`SACA_blended_custom_*.zip`) | RR only (189 station files) | | | | | not a source of other elements |
| SYNOP Tabing sheets (`SINOP-Tabing.xls`, `tabing922000.zip`) | SYNOP elements, Padang Tabing (96163) | 1 | not counted | | 1992-2002 [to verify] | sub-daily |
| SACA&D current release, other elements | [to verify: which elements exist for Indonesia] | | | | | not downloaded |
| BMKG Data Online, monthly (`dataonline.bmkg.go.id`) | monthly climate elements | UPT stations, at most 2 per request | | | last 2 years only | login; older data through PTSP (F82) |
| BMKG AWS Center (`awscenter.bmkg.go.id`) | automatic stations: rain, weather, radiation, soil, micro-climate | 1,435 listed (F82) | | | current | station list public (saved 2026-11-26, F82); observations need a login |
| WMO WIS2, BMKG DayCLI (daily climate values) | temperature, precipitation [to verify: full element list] | [to verify] | | | 2025-05-12 onward, as published | open core data via WIS2 global brokers (MQTT) and global cache; needs a collector that runs continuously (F83) |
| WMO WIS2, BMKG SYNOP | SYNOP elements | [to verify] | | | current | open core data via WIS2 (F83) |
| BMKG API or data cooperation through PTSP | AWS and station data | | | | | official route for automated access; PNBP rules apply (F83) |
| NOAA GSOD (Global Summary of the Day) | temperature, dew point, pressure, wind, visibility | [to verify] | | | | not downloaded; needs `/add-ref` before use |

Source locations on disk are listed in `temp/source-accounting-2026-11-25.md` (local only).

## Steps

1. Inventory: for each source above, list stations, elements, period and units; measure overlap with the
   build (done for the sources on disk, F81).
2. Download the SIHKA climatology publications (253 publications, one per post, variable and year).
3. Readers: extend `pu_sihka` and `sacad_zip` to the other elements; new readers only where a format is new.
4. Element rules: units, plausibility bounds per element (`schema.VALUE_BOUNDS` are provisional), daily mean
   definition per source (for example fixed-hour means versus max/min mean) [to verify per source].
5. QC per element: internal consistency (TN <= TG <= TX, HUN <= HU <= HUX), spikes and flat lines, copies
   between stations, and neighbour checks.
6. Day convention per element: the observation hour that closes the day for TX, TN and humidity differs
   from rainfall [to verify per source].
7. Export: one release per element family, in the same table layout as rainfall.

## Work item: SACA&D Jakarta temperature, 1866-1980

Status: planned, not started. First item of step 3, because it is the largest block of new days (F81).

### What it is

SACA&D 2013 blends `SACA_blend_tg.zip`, `SACA_blend_tn.zip`, `SACA_blend_tx.zip`, station 180
"PERMUKAAN JAKARTA (BATAVIA) OBS." (-6.183, 106.829). One source series per element (SOUID 294 TG, 295 TN,
296 TX), participant "Theo Brandsma". Measured 2026-11-26:

| Property | Value |
|---|---|
| Days with a value | 37,530 for each of TG, TN, TX, on the same days; 1866-1980 |
| Quality code 1 (suspect) | TG 1, TN 14, TX 13 |
| Range | TG 22.5 to 30.1 °C, TN 13.4 to 26.6 °C, TX 23.2 to 37.7 °C |
| TN <= TG <= TX | 100% of days |
| TG = (TX + TN) / 2 within 0.05 °C | 8% of days: TG is not the max/min mean [to verify: definition] |
| New days at site S00469 | TG 36,654, TN 37,164, TX 37,050 |
| Overlap with the build at S00469 | TG from 1973 (bmkg_xlsx, asean_comp, ghcnd); TN from 1980 and TX from 1979 |

The identical day counts come from one contributor delivering the three elements together, not from a
reading error.

### Open questions (decide before the work starts)

| Question | Why it matters | How to settle it |
|---|---|---|
| Same site as S00469? The record sits 0.4 km from GHCN and SACA&D SYNOP "JAKARTA/OBSERVATORY" (WMO 96745) and 3 km from BMKG Kemayoran | A wrong join attaches 115 years to the wrong place | Overlap 1973-1980 against the site's TG, TN, TX (r, mean difference); station history [to verify] |
| What is TG? | Mixing daily-mean definitions at one site breaks homogeneity | Compare with fixed-hour means where the build has them; source documentation (needs `/add-ref`) |
| Day window for TX and TN | The hour that closes the day differs between networks | Source documentation (needs `/add-ref`); lag test against the overlap |
| Origin of the series (Batavia digitisation by Theo Brandsma) | Citation and terms | Primary publication (needs `/add-ref`) |
| Merge test for temperature | `r_min` 0.8 and `equal_tol` 0.05 were set for rainfall (mm) | Set element-specific values after the overlap measurement |

### Changes

| File | Change |
|---|---|
| `src/wxgrid/readers/sacad_zip.py` | Accept `variables: [TG, TN, TX]` with a `{var}` path pattern; read each zip with the existing code and return one station row |
| `configs/idn_bmkg_sacad.yaml` | New source `sacad2013_temp`: `kind: blend_own`, path `F:/temp/station/sacad_bigc/SACA_blend_{var}.zip`, `scale: 0.1`, `units: degC`, `station_namespace: sacad2013t` (the key `sacad:180` is the rainfall station, with other coordinates), `own_coord_tol_deg: 0.02`, `day_convention` "[to verify]", citation; add to `merge.priority` after `sacad2013_extra` |
| `tests/test_consolidate.py` | Fake zip per element: one station row, three series, scale applied, quality code 1 -> `src_suspect` |
| `tools/check_sacad_jakarta_temp.py` (new) | Overlap 1973-1980 with the site's TG, TN, TX (r, mean difference, equal days), TN <= TG <= TX, TG versus (TX + TN) / 2 |
| Docs | `docs/sources.md` row, `docs/station-dataset.md` rule, a finding in `docs/findings.md`, status in this page |

### Method choices and their sources

| Choice | Source |
|---|---|
| SACA&D as a source; blended series; own source only | `van den Besselaar 2015` (`docs/references.md`) |
| Terms of use | `SACA&D daily data page` (`docs/references.md`) |
| Origin of the series, TG definition, TX / TN day window | unsourced, need `/add-ref` or a measurement |
| Plausibility bounds TG -5..45, TN -5..45, TX 0..50 °C (`schema.VALUE_BOUNDS`) | unsourced, provisional |
| Merge overlap thresholds for temperature | unsourced, provisional |

### Checks when done

1. Unit tests pass.
2. Rebuild: `sacad2013t:180` joins S00469, `needs_review` stays 0, the merged TG, TN, TX at S00469 gain about
   the new days above and TG starts in 1866; `merge_fillers.csv` gives each new series a status.
3. Rainfall unchanged: the release stays at 6,868,594 site-days and 1,819 sites.
4. `tools/inventory_variables.py` shows TG, TN, TX from 1866.

## Work item: WIS2 collector for BMKG DayCLI (and SYNOP)

Status: planned, not started. Source facts in F83.

### What it is

BMKG publishes daily climate values ("Daily Values Observations from Indonesia (DayCLI)",
`urn:wmo:md:id-bmkg:climate-surface-based-observations`, from 2025-05-12) and SYNOP reports
(`urn:wmo:md:id-bmkg:surface-based-observations`) as open core data on WMO WIS2. A WIS2 subscriber receives a
notification message per new file from a global broker (MQTT over TLS, port 8883, public login `everyone`) and
downloads the file from the link in the message (global cache or the BMKG node).

| Item | Value |
|---|---|
| DayCLI topic | `cache/a/wis2/id-bmkg/data/core/climate/surface-based-observations/daily` |
| Brokers (any one) | `gb.wis.cma.cn`, `globalbroker.meteo.fr`, `globalbroker.inmet.gov.br`, `wis2globalbroker.nws.noaa.gov` |
| Elements | temperature, precipitation per the catalogue keywords [to verify: full list] |
| Stations | [to verify] |
| File format | [to verify: BUFR expected for DayCLI] |
| History | none from WIS2: the stream starts when the collector starts; cache retention [to verify] |

### Open questions (decide before the work starts)

| Question | Why it matters | How to settle it |
|---|---|---|
| Which stations and elements does DayCLI carry? | Decides whether it adds anything beyond the BMKG workbooks and GHCN-Daily | Collect for a few days, decode, list stations and elements |
| File format and day definition per element | TX / TN / RR day windows must be read from the data, not assumed | Decode the files; WMO DayCLI guidance (needs `/add-ref`) |
| Where does the collector run? | A stream needs a machine that is always on; a gap is lost unless the cache still holds the files | Always-on machine or server [to verify options] |
| How long does the global cache keep files? | Sets the longest tolerable outage | WIS2 documentation (needs `/add-ref`) |
| Is SYNOP worth collecting too? | Sub-daily reports need daily aggregation rules; GHCN-Daily already carries GTS-derived daily values | Compare a few weeks with GHCN-Daily |
| Missing packages | `paho-mqtt` (MQTT) and `eccodes` (BUFR) are not installed in the miniforge environment (checked 2026-11-26) | Install by the user |

### Design

| Part | What |
|---|---|
| `tools/wis2_collect.py` (new) | Subscribe to the DayCLI topic on one broker (fallback to the next), validate each notification (data id, checksum), download the linked file once, write it under `F:/temp/station/wis2_bmkg/raw/YYYY/MM/DD/` and append the notification to a log; never re-download a known data id |
| `src/wxgrid/readers/wis2_daycli.py` (new) | Decode the stored files into stations, series and observations (one series per WIGOS station id and element), keeping the day window and any quality flags the files carry |
| `configs/idn_bmkg_sacad.yaml` | New source `wis2_daycli` with path, reader, units, `day_convention` from the decoded metadata, citation; merge priority after the BMKG workbooks |
| `tests/` | Decoder test on one stored sample file; collector test on a recorded notification (no network) |
| Docs | `docs/sources.md` row, a finding with the first measured counts, status in this page |

### Checks when done

1. The collector runs a week without gaps: one file per station-day expected, gaps listed.
2. Decoded values: stations matched to build sites by WIGOS / WMO number; overlap with the BMKG workbooks
   and GHCN-Daily (r, mean difference) for TX, TN, RR.
3. Rebuild: new source joins existing sites, `needs_review` stays 0, rainfall release unchanged unless the
   source is added to the rainfall merge on purpose.

### Not used

Pages that show station data behind a login or for monitoring (AWS Center, `awscenter.manvis.com`, the AWS
Rekayasa map at `202.90.199.132/aws-new`) are not data services; automated retrieval from them is outside
BMKG's terms of use (F83, F84). AWS observations come through PTSP.
