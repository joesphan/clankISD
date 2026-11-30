#!/usr/bin/env python3
"""Convert Parts Express loudspeaker driver data into WinISD .wdr files.

Data comes from the public Parts Express product API, which carries the
Thiele-Small parameters as structured fields. See README.md for the mapping.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date

API_URL = "https://www.parts-express.com/api/items"
USER_AGENT = "clankISD/1.0 (+https://github.com/joesphan/clankISD)"

FT3_TO_M3 = 0.028316846592
CM2_TO_M2 = 1e-4

# WinISD key, Parts Express field, multiplier to SI units
FIELDS = [
    ("Qts", "custitem_pe_total_q_qts", 1.0),
    ("Znom", "custitem_pe_impedance", 1.0),
    ("Fs", "custitem_pe_resonant_frequency_fs", 1.0),
    ("Pe", "custitem_pe_power_handling_rms", 1.0),
    ("SPL", "custitem_pe_sensitivity", 1.0),
    ("Re", "custitem_pe_dc_resistance_re", 1.0),
    ("Le", "custitem_pe_voice_coil_inductance_le", 1e-3),   # mH -> H
    ("BL", "custitem_pe_bl_product_bl", 1.0),
    ("Xmax", "custitem_pe_max_linear_excursion", 1e-3),     # mm -> m
    ("Cms", "custitem_pe_mech_comp_suspension", 1e-3),      # mm/N -> m/N
    ("Qms", "custitem_pe_mechanical_q_qms", 1.0),
    ("Qes", "custitem_pe_electromagnetic_q_qes", 1.0),
    ("Mms", "custitem_pe_diaphragm_mass_airload", 1e-3),    # g -> kg
    ("Sd", "custitem_pe_surface_area_of_cone_sd", CM2_TO_M2),
    ("Vas", "custitem_pe_compliance_equiv_volume", FT3_TO_M3),
]

ILLEGAL = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def fetch_item(query):
    """Return the best matching Parts Express item for a SKU or model query."""
    url = "%s?%s" % (API_URL, urllib.parse.urlencode({"q": query, "fieldset": "details"}))
    request = urllib.request.Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    })
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.load(response)

    items = payload.get("items") or []
    if not items:
        raise SystemExit("no Parts Express product found for %r" % query)

    wanted = query.strip().lower()
    for item in items:
        if str(item.get("itemid", "")).lower() == wanted or str(item.get("mpn", "")).lower() == wanted:
            return item
    return items[0]


def number(item, key):
    value = item.get(key)
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None


def fmt(value):
    text = ("%.10f" % value).rstrip("0").rstrip(".")
    return text if text not in ("", "-0") else "0"


def build_wdr(item):
    brand = (item.get("custitem_pe_brand") or item.get("manufacturer") or "").strip()
    model = (item.get("mpn") or "").strip()
    if not model:
        model = (item.get("displayname") or "Unknown").strip()

    lines = ["[Driver]"]
    lines.append("Brand=%s" % brand)
    lines.append("Model=%s" % model)
    lines.append("Manufacturer=%s" % brand)
    lines.append("ProvidedBy=Parts Express (SKU %s)" % item.get("itemid", ""))
    source = item.get("urlcomponent", "")
    lines.append("Comment=Source: https://www.parts-express.com/%s" % source)
    today = date.today().strftime("%Y%m%d")
    lines.append("DateAdded=%s" % today)
    lines.append("DateModified=%s" % today)

    missing = []
    for key, field, scale in FIELDS:
        value = number(item, field)
        if value is None or value == 0:
            missing.append(key)
            continue
        lines.append("%s=%s" % (key, fmt(value * scale)))

    # WinISD calculates the rest from these; a short file loads fine.
    return "\n".join(lines) + "\n", missing


def filename(item):
    brand = (item.get("custitem_pe_brand") or "").strip()
    model = (item.get("mpn") or item.get("displayname") or "driver").strip()
    name = ("%s %s" % (brand, model)).strip()
    return ILLEGAL.sub("_", name) + ".wdr"


def main():
    parser = argparse.ArgumentParser(
        description="Convert Parts Express driver data into WinISD .wdr files.")
    parser.add_argument("query", nargs="+", help="Parts Express SKU or model (e.g. 295-374 or RS180-4)")
    parser.add_argument("-o", "--out", default=".", help="output directory (default: .)")
    parser.add_argument("--json", action="store_true", help="print the raw API item as JSON")
    args = parser.parse_args()

    os.makedirs(args.out, exist_ok=True)
    for query in args.query:
        item = fetch_item(query)
        if args.json:
            print(json.dumps(item, indent=2))
            continue
        text, missing = build_wdr(item)
        path = os.path.join(args.out, filename(item))
        with open(path, "w", encoding="utf-8", newline="\r\n") as handle:
            handle.write(text)
        print("%s  (%s)" % (path, item.get("displayname", "")))
        if missing:
            print("  missing: %s" % ", ".join(missing))


if __name__ == "__main__":
    main()
