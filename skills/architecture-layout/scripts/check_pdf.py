"""Check PDF vectors; role-dependent fills and arrow targets require source review."""
import sys
import pymupdf as fitz
import json
from pathlib import Path
t=json.loads((Path(__file__).resolve().parents[1]/'references/style.json').read_text())
colors=set(t['roles'].values())
bad=False
with fitz.open(sys.argv[1]) as doc:
    for page in doc:
        drawings=page.get_drawings()
        fonts={a[3].split('+')[-1].replace(' ','') for a in page.get_fonts()}
        widths={round(a['width'],3) for a in drawings if a.get('width')}
        paints={'#%02X%02X%02X'%tuple(round(255*x) for x in a[k]) for a in drawings for k in ('color','fill') if a.get(k) and len(a[k])==3}
        alpha={round(a['fill_opacity'],3) for a in drawings if a.get('fill')}
        issue=(not page.get_text().strip() or fonts!={'MicrosoftYaHei'} or not widths or
               widths-set(t['stroke_pt'].values()) or paints-colors or alpha-{.5,1.})
        if '修订稿' in page.get_text():issue=True
        for title in page.search_for('设计判断'):
            center=(title.tl+title.br)*.5
            boxes=[v for v in drawings if v.get('fill') and v['rect'].contains(center)]
            if not boxes:issue=True
            else:
                block=min(boxes,key=lambda v:v['rect'].get_area())
                bg='#%02X%02X%02X'%tuple(round(255*x) for x in block['fill'])
                if bg!=t['roles']['decisionFill'] or block['fill_opacity']!=1:issue=True
        print(page.number+1,'REVIEW' if issue else 'OK',sorted(fonts),sorted(widths),'extra RGB',sorted(paints-colors),'fill',sorted(alpha))
        bad |= bool(issue)
sys.exit(int(bad))
