#!/usr/bin/env python3
# save as tools/taslan_xml_generator.py
import json, pathlib, subprocess, xml.etree.ElementTree as ET, concurrent.futures

ROOT   = pathlib.Path(__file__).resolve().parents[1]          # ~/efp-seq
META   = ROOT/'datasets/taslan/metadata.json'
BAMDIR = ROOT/'bam/taslan'                                    # symlink location
XMLOUT = ROOT/'cgi-bin/data/taslan.xml'

def count_mapped(bam):
    mapped = 0
    for ln in subprocess.check_output(['samtools', 'idxstats', bam]).splitlines():
        mapped += int(ln.split()[2])
    return bam, str(mapped)

meta = json.loads(META.read_text())
dataset = ET.Element('DATASET', name=meta['dataset_name'])
ET.SubElement(dataset, 'MAXYSCALE').text = '800'
samples = ET.SubElement(dataset, 'SAMPLES')

# run idxstats in parallel on all 12 BAMs
bam_paths = [str(BAMDIR/f"{rec['id']}.sortedByCoord.out.bam") for rec in meta['samples']]
with concurrent.futures.ThreadPoolExecutor(max_workers=12) as exe:
    counts = dict(exe.map(count_mapped, bam_paths))

for rec in meta['samples']:
    bam = BAMDIR/f"{rec['id']}.sortedByCoord.out.bam"
    ET.SubElement(
        samples, 'SAMPLE',
        tissue           = rec['tissue'],
        record           = rec['id'],
        filedir          = 'bam/taslan',
        filename         = bam.name,
        hexcodecolour    = rec['color'],
        readMappedNumber = counts[str(bam)]
    )

ET.ElementTree(dataset).write(XMLOUT, encoding='UTF-8', xml_declaration=True)
print(f"✔  Wrote {XMLOUT}")
