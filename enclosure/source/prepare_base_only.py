"""Publish one checked base STL and its editable model; no enclosure parts."""
import json,shutil
from pathlib import Path
from stl_check import stl

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'output/base_only_work';DEST=ROOT/'output/BASE_ONLY'
r=json.loads((WORK/'checks.json').read_text())
assert not r['geometry_failures'] and not r['nominal_intersections'],r
assert r['printable_parts']==1 and r['pi_locating_pins_present'] is False
assert r['pi_original_support_restored'] is True
assert r['pi_added_platform_present'] is False and r['pi_added_blocks_present'] is False
assert r['wheel_size_changed'] is False
_,_,s=stl(WORK/r['stl'])
assert s['dimensions_mm']==[210.0,260.0,67.0] and s['connected_components']==1
DEST.mkdir(parents=True,exist_ok=True)
expected={r['stl'],'Adelonix_BASE_ONLY.blend','START_HERE.md'}
assert not {p.name for p in DEST.iterdir()}-expected,'Unexpected file in base-only delivery'
for name in [r['stl'],'Adelonix_BASE_ONLY.blend']:shutil.copyfile(WORK/name,DEST/name)
shutil.copyfile(ROOT/'docs/BASE_ONLY_PRINT_GUIDE.md',DEST/'START_HERE.md')
assert len(list(DEST.glob('*.stl')))==1
assert (DEST/r['stl']).read_bytes()==(WORK/r['stl']).read_bytes()
print('BASE_ONLY_READY',DEST/r['stl'])
print('210 x 260 x 67 mm / original raised Pi support restored / no added platform, blocks or locating tips')
