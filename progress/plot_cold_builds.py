"""Regenerate cold-builds.svg next to this file with the Python standard library."""
import csv
import math
from collections import defaultdict
from html import escape
from pathlib import Path
from statistics import mean
from decimal import Decimal, ROUND_HALF_UP

HERE = Path(__file__).resolve().parent
PROGRAMS = ('cf-af3', 'cf-ef2', 'cf-af2', 'cf-rfd4p', 'cf-msap', 'cf-plm', 'cf-bioemu2')
RUNS = ('n784', 'n789')
METRICS = ('compiler_cpu_s', 'wall_s')


def read_rows():
    pairs = defaultdict(dict)
    with (HERE / 'cold-builds.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            key = r['program'], r['order']
            assert r['program'] in PROGRAMS and r['order'] in ('AB', 'BA')
            assert r['arch'] == 'sm_90a' and r['cpus'] == '16'
            assert r['run'] in RUNS and r['run'] not in pairs[key]
            assert all(math.isfinite(float(r[m])) and float(r[m]) > 0 for m in METRICS)
            pairs[key][r['run']] = r
    for (_, order), obs in pairs.items():
        assert tuple(obs) == (RUNS if order == 'AB' else RUNS[::-1])
    assert len(pairs) == 2 * len(PROGRAMS)
    return pairs


def summarize(pairs):
    values = {}
    for program in PROGRAMS:
        rows = [pairs[program, order] for order in ('AB', 'BA')]
        values[program] = [
            [mean(Decimal(r[tag][m]) for r in rows) for tag in RUNS] for m in METRICS
        ]
    values['Total'] = [[sum(v[i][j] for v in values.values()) for j in range(2)] for i in range(2)]
    return values


def saving(a, b):
    return float(100 * (1 - b / a))


def figure(values):
    ink, muted, faint = '#142c44', '#445d72', '#dbe4eb'
    colors = ('#126b66', '#315fa4')
    labels = ('Compiler CPU seconds', 'Elapsed seconds')
    cells = (198, 747)
    totals = values['Total']
    highest = max(saving(*x) for row in values.values() for x in row)
    assert min(saving(*x) for row in values.values() for x in row) >= 0
    domain = max(5, 5 * math.ceil(highest / 5))
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="818" viewBox="0 0 1280 818" role="img" aria-labelledby="title description">',
        '<title id="title">Cold builds on 16 CPUs for sm_90a</title>',
        '<desc id="description">Seven programs. Batch 69 to the Batch 70 candidate. '
        f'Compiler CPU time fell by {saving(*totals[0]):.1f}% and summed elapsed time by {saving(*totals[1]):.1f}%. '
        'Each row averages two build orders.</desc>',
        '<style>text{font-family:"Lato","Segoe UI",Arial,sans-serif;font-variant-numeric:tabular-nums}</style>',
        '<rect width="1280" height="818" fill="#fff"/>',
    ]
    def text(x, y, s, size=20, color=ink, weight=400, anchor='start'):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                     f'font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def rect(x, y, w, h, color, rad=0):
        parts.append(f'<rect x="{x}" y="{y}" width="{w:.2f}" height="{h}" rx="{rad}" fill="{color}"/>')
    text(40, 43, 'COLABFOLD CUDA     /     FASTER', 16, muted, 700)
    text(1240, 43, 'H100 target   ·   sm_90a   ·   16 CPUs', 18, muted, 600, 'end')
    text(40, 97, 'Cold builds across seven programs', 42, ink, 800)
    text(40, 136, 'Batch 69   →   Batch 70 candidate     ·     Mean of both build orders', 22, muted)
    rect(40, 164, 1200, 2, faint)
    text(40, 210, 'Program', 21, ink, 700)
    for x, color, label in zip(cells, colors, labels):
        text(x, 210, label, 21, ink, 700)
        text(x + 488, 210, 'Reduction', 19, color, 700, 'end')
    for i, (program, row) in enumerate(values.items()):
        y = 255 + i * 56
        total = program == 'Total'
        if total:
            rect(24, y - 36, 1232, 59, '#edf3f6', 9)
        else:
            rect(40, y - 36, 1200, 1, faint)
        text(40, y, program, 21, ink, 800 if total else 600)
        for j, ((a, b), x, color) in enumerate(zip(row, cells, colors)):
            frac = saving(a, b)
            def fmt(v):
                return f'{v.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP):,.1f}'.removesuffix('.0')
            text(x + 78, y, fmt(a), 20, muted, 600 if total else 400, 'end')
            text(x + 103, y, '→', 21, muted, 400, 'middle')
            text(x + 203, y, fmt(b), 20, ink, 700, 'end')
            rect(x + 226, y - 13, 175, 12, '#e6ecef' if not total else '#d0dde4', 4)
            rect(x + 226, y - 13, 175 * frac / domain, 12, color, 4)
            text(x + 488, y, f'{frac:.1f}%', 21, color, 800, 'end')
    text(40, 747, f'Bar scale 0–{domain}%. Totals sum the seven means. Elapsed time includes linking.', 18, muted)
    text(40, 781, 'Both orders finished for all seven programs. Each build started cold. The interrupted run is excluded.', 18, muted)
    parts.append('</svg>')
    return '\n'.join(parts) + '\n'


if __name__ == '__main__':
    pairs = read_rows()
    output = figure(summarize(pairs))
    (HERE / 'cold-builds.svg').write_text(output, encoding='utf-8')
