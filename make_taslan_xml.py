#!/usr/bin/env python3
"""
make_taslan_xml.py
Generate eFP‑Seq Browser XML for *Tasmannia lanceolata*.

Run from the repo root:

    python make_taslan_xml.py > cgi-bin/data/taslan.xml
"""

import json, pathlib, xml.sax.saxutils as X

# ─── constants ─────────────────────────────────────────
AUTHOR          = "Adaptive Evolution Lab, Melbourne University"
CONTACT         = "alexandre.fournier@unimelb.edu.au"
READ_MAP_METHOD = "STAR two-pass"
SVG_SUBUNIT     = "generic"  
SPECIES         = "Tasmannia lanceolata"
BAM_TYPE        = "Local"    # or "Amazon AWS" / "Google Drive"
# ────────────────────────────────────────────────────────────────────

# Map tissues to SVG files
TISSUE_SVGS = {
    "Female flower": "cgi-bin/SVGs/female_flower.svg",
    "Green seed": "cgi-bin/SVGs/seed.svg",
    "Mature berry": "cgi-bin/SVGs/berry.svg",
    "Male flower": "cgi-bin/SVGs/male_flower.svg",
    "Mature leaf": "cgi-bin/SVGs/leaf.svg",
    "Mature seed": "cgi-bin/SVGs/seed.svg",
    "Old berry": "cgi-bin/SVGs/berry.svg",
    "Old leaf": "cgi-bin/SVGs/leaf.svg",
    "Old seed": "cgi-bin/SVGs/seed.svg",
    "Red leaf": "cgi-bin/SVGs/leaf.svg",
    "Root": "cgi-bin/SVGs/root.svg",
    "Yellow leaf": "cgi-bin/SVGs/leaf.svg",
}
# Fallback if mismatch
FALLBACK_SVG = "cgi-bin/img/blank.svg"

root   = pathlib.Path(__file__).resolve().parent
meta   = json.loads((root / "taslan_metadata.json").read_text())
bam_ls = (root / "taslan_bam_list.txt").read_text().splitlines()

def esc(s): return X.escape(str(s))

print('<?xml version="1.0" encoding="UTF-8"?><files xmltitle="Tasmannia lanceolata RNA-seq" '
      f'author="{esc(AUTHOR)}" '
      f'contact="{esc(CONTACT)}">')

for sample, bam in zip(meta["samples"], bam_ls):
    sid    = sample["id"]          # e.g. FF_final_Aligned
    tissue = sample["tissue"]      # e.g. Female flower
    colour = sample["color"].replace("#", "0x")
    fname  = pathlib.Path(bam).name
    svg_name = TISSUE_SVGS.get(tissue, FALLBACK_SVG)

    # --- attributes --------------------------
    attrs = (
        ('info',               tissue),
        ('record_number',      sid),
        ('foreground',         colour),
        ('hex_colour',         colour),
        ('bam_type',           BAM_TYPE),
        ('name',               bam),
        ('filename',           fname),
        ('total_reads_mapped', '0'),
        ('read_map_method',    READ_MAP_METHOD),
        ('publication_link',   ''),
        ('svg_subunit',        SVG_SUBUNIT),
        ('svgname',            svg_name),
        ('species',            SPECIES),
        ('description',        tissue),
        ('url',                '')         # leave blank per spec
    )
    attr_txt = ' '.join(f'{k}="{esc(v)}"' for k, v in attrs)

    print(f'  <file {attr_txt}>')
    print(f'    <controls><bam_exp>{sid}</bam_exp></controls>')
    print(f'    <groupwith><bam_exp>{sid}</bam_exp></groupwith>')
    print( '  </file>')

print('</files>')
