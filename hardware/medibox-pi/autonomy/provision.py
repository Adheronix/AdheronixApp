"""One-time ONLINE provisioning; never imported by the navigation runtime."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import urllib.request

SOURCES = {
    'apriltag':('https://github.com/AprilRobotics/apriltag.git','8948f956fe271014948eeb87f7f9bbc25646fd0a'),
    'depth-anything-v2':('https://github.com/DepthAnything/Depth-Anything-V2.git','a561b849ebae10a6f5ef49e26c83cbbcd36c71bf'),
    'fast-depth':('https://github.com/dwofk/fast-depth.git','e68492011609c9bfb7de6d402da5d1d201d95bd9'),
    'visualnav-transformer':('https://github.com/robodhruv/visualnav-transformer.git','dca79815b704e5aa9c6bdc3082351f9e3b2848c2'),
    'diffusion_policy':('https://github.com/real-stanford/diffusion_policy.git','5ba07ac6661db573af695b419a7947ecb704690f'),
}


def download(url, target):
    if target.exists():
        return
    temp = target.with_suffix(target.suffix+'.partial')
    with urllib.request.urlopen(url,timeout=60) as response, temp.open('wb') as output:
        while data := response.read(1024*1024):
            output.write(data)
    temp.replace(target)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--yolo',action='store_true',help='Download and export YOLO26n at 320 pixels')
    parser.add_argument('--nomad',action='store_true',help='Download official optional experiment checkpoint')
    args=parser.parse_args()
    root=args.root.resolve()
    root.mkdir(parents=True,exist_ok=True,mode=0o700)
    os.chdir(root)
    provenance={}
    for name,(url,revision) in SOURCES.items():
        path=root/name
        if not path.exists():
            subprocess.run(['git','clone','--depth','1',url,str(path)],check=True)
            subprocess.run(['git','-C',str(path),'fetch','--depth','1','origin',revision],check=True)
            subprocess.run(['git','-C',str(path),'checkout','--detach',revision],check=True)
        commit=subprocess.check_output(['git','-C',str(path),'rev-parse','HEAD'],text=True).strip()
        if commit!=revision:
            raise ValueError('Existing source revision differs; use a new assets directory: '+name)
        provenance[name]=dict(url=url,commit=commit)
    download('https://huggingface.co/depth-anything/Depth-Anything-V2-Small/resolve/main/depth_anything_v2_vits.pth',root/'depth_anything_v2_vits.pth')
    try:
        download('https://datasets.lids.mit.edu/fastdepth/results/mobilenet-nnconv5-skipadd-pruned/model_best.pth.tar',root/'fastdepth.pth.tar')
    except Exception as exc:
        provenance['fastdepth_checkpoint_error']=type(exc).__name__+': '+str(exc)
    if args.yolo:
        from ultralytics import YOLO
        YOLO('yolo26n.pt').export(format='ncnn',imgsz=320,device='cpu',half=False)
    if args.nomad:
        import gdown
        if not (root/'nomad.pth').exists():
            gdown.download(id='1YJhkkMJAYOiKNyCaelbS_alpUpAJsOUb',output=str(root/'nomad.pth'),quiet=False)
    for path in [*root.glob('*.p*'),*root.glob('yolo26n_ncnn_model/model.ncnn.*')]:
        if path.is_file():
            provenance[str(path.relative_to(root))]=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size)
    (root/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    print('Provisioned local assets; source revisions and SHA256 recorded',flush=True)


if __name__=='__main__':
    main()
