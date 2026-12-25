"""Run synthetic checks without Rhino Desktop or project files."""
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

import rhino3dm

root = Path(__file__).resolve().parent
skills = root / 'skills'
subprocess.run([sys.executable, '-m', 'unittest', 'test_core'],
               cwd=root / 'architecture-core', check=True)
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp)
    mass = skills / 'program-to-massing'
    out = base / 'output'
    subprocess.run([sys.executable, mass/'scripts/build.py',
                    mass/'examples/rooms.json', out, 'layout'], check=True)
    audit = json.loads((out/'audit.json').read_text(encoding='utf8'))
    assert not audit['errors'] and audit['measured']['总量'] == 48
    model = rhino3dm.File3dm.Read(str(out/'layout.3dm'))
    assert len(model.Objects) == 2 and all(o.Geometry.IsValid for o in model.Objects)
    def line(length):
        return [dict(id='a', role='wall', points=[[0, 0], [length, 0]])]
    src, report, svg = [base/name for name in ('input.json','report.json','overlay.svg')]
    src.write_text(json.dumps(dict(tolerance_mm=.1, source=line(20), model=line(10))))
    subprocess.run([sys.executable, skills/'rhino-cad-review-beta/scripts/overlay.py',
                    src, report, svg], check=True)
    result = json.loads(report.read_text())
    assert result['missing'] and not result['extra'] and svg.stat().st_size
    calc = runpy.run_path(str(skills/'rhino-window-openings/scripts/window_levels.py'))
    win = calc['calculate']([dict(base=0, upper=3000)], 800, 400)[0]
    assert win['bottom'] == 800 and win['top'] == 2600
print('OK')
