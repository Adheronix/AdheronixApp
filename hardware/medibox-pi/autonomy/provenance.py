"""Record local model hashes and runtime versions without network access."""
import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    record=json.loads((args.assets/'provenance.json').read_text())
    for relative in ('nomad.pth','depth_anything_v2_vits.pth','yolo26n.pt',
                     'yolo26n_ncnn_model/model.ncnn.param','yolo26n_ncnn_model/model.ncnn.bin'):
        path=args.assets/relative
        if path.is_file(): record[relative]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
    record['runtime']=dict(python=platform.python_version(),machine=platform.machine(),packages={})
    for name in ('torch','torchvision','ultralytics','ncnn','pnnx','opencv-python','numpy','diffusers','einops','efficientnet-pytorch'):
        try: record['runtime']['packages'][name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: pass
    try:
        record['throttlingAfterBench']=subprocess.check_output(['vcgencmd','get_throttled'],text=True,timeout=5).strip()
    except (OSError,subprocess.SubprocessError): record['throttlingAfterBench']='unavailable'
    record['nomadCheckpointSource']='https://drive.google.com/file/d/1YJhkkMJAYOiKNyCaelbS_alpUpAJsOUb/view'
    args.output.write_text(json.dumps(record,indent=2)+'\n')
    os.chmod(args.output,0o600)


if __name__=='__main__': main()
