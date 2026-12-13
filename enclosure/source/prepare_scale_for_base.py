"""Package exactly two scale STLs, one editable model and one guide."""
import json,hashlib,shutil,zipfile
from pathlib import Path
from stl_check import stl

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'output/scale_for_base_work';DEST=ROOT/'output/STAND_AND_TRAY'
r=json.loads((WORK/'checks.json').read_text())
assert not r['geometry_failures'] and not r['nominal_intersections'],r
assert r['base_modified'] is False and r['printable_parts']==2
assert r['separate_spacer_blocks']==0 and r['under_cell_bar'] is False
assert hashlib.sha256((ROOT/r['base_stl']).read_bytes()).hexdigest()==r['base_sha256']
assert hashlib.sha256((ROOT/'output/BASE_ONLY/Adelonix_BASE_ONLY.blend').read_bytes()).hexdigest()==r['base_native_sha256']
DEST.mkdir(parents=True,exist_ok=True)
expected={'01_LOADCELL_STAND.stl','02_MEDICINE_TRAY.stl','Adelonix_Stand_and_Tray.blend','START_HERE.md'}
assert not {p.name for p in DEST.iterdir()}-expected,'Unexpected file in scale delivery'
for p in r['parts']:
    _,_,check=stl(WORK/p['file'])
    assert check['connected_components']==1
    shutil.copyfile(WORK/p['file'],DEST/p['file'])
shutil.copyfile(WORK/'Adelonix_Stand_and_Tray.blend',DEST/'Adelonix_Stand_and_Tray.blend')
shutil.copyfile(ROOT/'docs/STAND_AND_TRAY_260x210.md',DEST/'START_HERE.md')
assert {p.name for p in DEST.iterdir()}==expected
archive=ROOT/'output/Adelonix_Stand_and_Tray_for_260x210_Base.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(DEST.iterdir()):z.write(p,Path('STAND_AND_TRAY')/p.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==4
print('TWO_PART_SCALE_KIT_READY',archive)
print('Existing base untouched; only 2 STLs; real sensor excluded; measured sensor fit unverified')
