# clankISD

Convert [Parts Express](https://www.parts-express.com/) loudspeaker driver data into WinISD `.wdr` driver files.

Parts Express product pages expose their Thiele-Small parameters through the site's item API. `pe2wdr.py` fetches one or more products by SKU or model, converts the published values to SI units, and writes WinISD driver files.

## Usage

```sh
./pe2wdr.py 295-374                      # by Parts Express SKU
./pe2wdr.py RS180-4 UM18-22 PS95-8       # by model, several at once
./pe2wdr.py 295-374 -o drivers/          # choose output directory
./pe2wdr.py 295-374 --json               # dump the raw API record
```

Output is named `<Brand> <Model>.wdr`, e.g. `Dayton Audio RS180-4.wdr`. Missing parameters are reported on stderr.

## Field mapping

All values are converted to the SI units WinISD stores in `.wdr` files.

| WinISD | Parts Express field | Conversion |
|---|---|---|
| `Qts` | `custitem_pe_total_q_qts` | — |
| `Znom` | `custitem_pe_impedance` | — |
| `Fs` | `custitem_pe_resonant_frequency_fs` | — |
| `Pe` | `custitem_pe_power_handling_rms` | — |
| `SPL` | `custitem_pe_sensitivity` | — |
| `Re` | `custitem_pe_dc_resistance_re` | — |
| `Le` | `custitem_pe_voice_coil_inductance_le` | mH → H |
| `BL` | `custitem_pe_bl_product_bl` | — |
| `Xmax` | `custitem_pe_max_linear_excursion` | mm → m |
| `Cms` | `custitem_pe_mech_comp_suspension` | mm/N → m/N |
| `Qms` | `custitem_pe_mechanical_q_qms` | — |
| `Qes` | `custitem_pe_electromagnetic_q_qes` | — |
| `Mms` | `custitem_pe_diaphragm_mass_airload` | g → kg |
| `Sd` | `custitem_pe_surface_area_of_cone_sd` | cm² → m² |
| `Vas` | `custitem_pe_compliance_equiv_volume` | ft³ → m³ |

WinISD calculates the remaining fields (`Vd`, `Rms`, `Dd`, `EBP`, `no`, …) from these; `.wdr` files with only the core block load correctly.

## Output format

`.wdr` is a plain-text INI file with a single `[Driver]` section, `Key=Value` lines, decimal points, and CRLF line endings:

```ini
[Driver]
Brand=Dayton Audio
Model=RS180-4
ProvidedBy=Parts Express (SKU 295-374)
Qts=0.46
Znom=4
Fs=38.4
Pe=60
SPL=89.2
Re=3.1
Le=0.00045
BL=4.71
Xmax=0.006
Cms=0.00097
Qms=2.13
Qes=0.59
Mms=0.0178
Sd=0.01247
Vas=0.0212376349
```

## Installing into WinISD

WinISD reads drivers from its `drivers` folder. Copy the generated files there, or use **Load** in the New Project dialog to import a single file.

Under Wine, the default clankISD prefix path is:

```
~/.var/app/org.winehq.Wine/data/winisd/drive_c/Program Files (x86)/WinISD/drivers
```

## Caveats

- Parts Express publishes nominal datasheet values, not measured ones.
- `Vas` is published in ft³ on the US site.
- Dual-voice-coil wiring is not encoded; `numVC`/`VCCon` are left at WinISD's defaults.
- Fields the product API omits are listed when a file is generated; WinISD may derive some of them, others stay blank.

## Layout

```
pe2wdr.py       # the converter
```
