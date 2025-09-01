#!/usr/bin/env python3
"""
Return a JSON object identical to BAR's gene_structure_by_locus.php but
for *Tasman­nia lanceolata*.  Works with Taslan_annotation.clean.gff
where exons are recorded as CDS features and parents look like:

    ID=gene_15775          ← gene
    ID=rna-...;Parent=gene_15775   ← mRNA
    <CDS ... Parent=rna-...>       ← CDS we will draw
"""
import cgi, json, pathlib, io, base64, sys
from PIL import Image, ImageDraw
import os, sys

# … keep imports …

def send_cors():
    print("Access-Control-Allow-Origin: *")
    print("Access-Control-Allow-Methods: GET, OPTIONS")
    print("Access-Control-Allow-Headers: *")

if os.environ.get("REQUEST_METHOD") == "OPTIONS":
    print("Status: 204 No Content")
    send_cors()
    print()          # blank line ends the header section
    sys.exit()

print("Content-Type: application/json")
send_cors()
print()              # blank line ends the header section



##  ───────────────────────────────────────
GFF = pathlib.Path("/home/student.unimelb.edu.au/nqdao/Taslan/GENOME/Taslan_annotation.clean.gff")
## ──────────────────────────────────────────────────────────────────────────────

# ---------- tiny parser ----------------------------------
def get_cds_by_gene(gene_id: str):
    """
    Return (start, end, strand, list_of_CDS_coords) for the first transcript
    of gene_id. We treat CDS as 'exon bars'.
    """
    cds_coords, strand, g_start, g_end = [], None, None, None
    mrna_id = None  # Change: single ID, not set

    if not GFF.exists():
        print("DEBUG: GFF file not found: " + str(GFF), file=sys.stderr)
        raise FileNotFoundError("GFF not found")

    try:
        with GFF.open() as fh:
            print("DEBUG: Opened GFF successfully", file=sys.stderr)
            for ln in fh:
                if ln[0] == "#":
                    continue
                flds = ln.rstrip("\n").split("\t")
                if len(flds) != 9:
                    continue
                chrom, src, feat, start, end, score, st, phase, attrs = flds
                start, end = int(start), int(end)

                a = {kv.split("=", 1)[0]: kv.split("=", 1)[1]
                     for kv in attrs.split(";") if "=" in kv}

                if feat == "gene" and a.get("ID") == gene_id:
                    g_start, g_end, strand = start, end, st
                    chrom = chrom  # Set here (flds[0] is chrom)

                elif feat == "mRNA" and a.get("Parent") == gene_id:
                    if mrna_id is None:  # Add: only set first
                        mrna_id = a["ID"]
                        strand = st

                elif feat == "CDS" and a.get("Parent") == mrna_id:  # Change: == mrna_id, not in set
                    cds_coords.append((start, end))
                    if g_start is None or start < g_start:
                        g_start = start
                    if g_end is None or end > g_end:
                        g_end = end

                # optimisation: break once past the gene region
                if g_end and start > g_end + 10000:
                    break
    except OSError as e:
        print("DEBUG: GFF open failed: " + str(e), file=sys.stderr)
        raise

    return g_start, g_end, strand or "+", cds_coords, chrom
# ---------------------------------------------------------------------------

def draw_gene_png(start, end, cds, strand):
    W, H = 160, 8
    span = (end - start) or 1
    scale = W / span
    img = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    drw = ImageDraw.Draw(img)

    # dark-green boxes for CDS
    for s, e in cds:
        x1 = int((s - start) * scale)
        x2 = max(x1 + 1, int((e - start) * scale))
        drw.rectangle([(x1, 1), (x2, H - 2)], fill="#2E7D32")

    # little direction arrow
    arrow = [(W - 6, H // 2), (W - 1, H // 2)] \
        if strand == "+" else [(1, H // 2), (6, H // 2)]
    drw.line(arrow, fill="#2E7D32", width=1)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()

# ---------- CGI entry-point -------------------------------------------------
form = cgi.FieldStorage()
gene = form.getfirst("locus", "")
try:
    print("DEBUG: Query for gene: " + gene, file=sys.stderr)
    start, end, strand, cds, chrom = get_cds_by_gene(gene)
    print("DEBUG: Found cds: " + str(len(cds)), file=sys.stderr)
    if not cds:
        print(json.dumps({"status": "error", "msg": f"{gene} not found"}))
        sys.exit()
    print(json.dumps({
        "locus": gene,
        "locus_start": start,
        "locus_end": end,
        "chrom": chrom,
        "variant_count": 1,
        "splice_variants": [{
            "gene_structure": draw_gene_png(start, end, cds, strand),
            "uniqueID": "transcript1",
            "exon_coordinates": [{"exon_start": s, "exon_end": e} for s, e in sorted(cds)]
        }]
    }))
except Exception as e:
    print("DEBUG: Exception in main: " + str(e) + traceback.format_exc(), file=sys.stderr)
    print(json.dumps({"status": "error", "msg": "Server error: " + str(e)}))
    sys.exit()
