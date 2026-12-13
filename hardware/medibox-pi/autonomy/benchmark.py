"""Offline, CPU-only, motor-incapable benchmarking. One model per process."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import resource
import socket
import statistics
import time


def deny_network(*args,**kwargs):
    raise RuntimeError('Network disabled during offline benchmark')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model',choices=['apriltag','yolo26n','depth-anything-v2-small','fastdepth','nomad'],required=True)
    parser.add_argument('--assets',type=Path,required=True)
    parser.add_argument('--frames',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--iterations',type=int,default=20)
    parser.add_argument('--warmup',type=int,default=3)
    parser.add_argument('--threads',type=int,default=2)
    parser.add_argument('--input-size',type=int,default=518)
    parser.add_argument('--motor-battery-off',action='store_true',required=True)
    args=parser.parse_args()
    if not 1<=args.iterations<=500 or not 0<=args.warmup<=20 or not 1<=args.threads<=4:
        parser.error('Invalid benchmark bounds')
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',YOLO_AUTOINSTALL='false',OMP_NUM_THREADS=str(args.threads),OPENBLAS_NUM_THREADS=str(args.threads))
    # Fail any dependency that attempts a download. No serial/GPIO imports.
    socket.socket.connect=deny_network
    socket.socket.connect_ex=deny_network
    socket.create_connection=deny_network
    report=dict(model=args.model,motors='physically disabled by operator',offline=True,
                machine=platform.machine(),python=platform.python_version(),threads=args.threads,
                accuracy=None,accuracyNote='Requires held-out annotated environment frames; latency does not establish accuracy')
    started=time.perf_counter()
    try:
        import cv2
        import numpy as np
        cv2.setNumThreads(args.threads)
        paths=sorted(p for p in args.frames.iterdir() if p.suffix.lower() in ('.png','.jpg','.jpeg'))
        frames=[cv2.imread(str(p)) for p in paths]
        if not frames or any(f is None for f in frames):
            raise ValueError('Provide valid local camera frames')
        report['frames']=len(frames)
        report['frameDigest']=hashlib.sha256(b''.join(hashlib.sha256(p.read_bytes()).digest() for p in paths)).hexdigest()
        report['resolution']=[frames[0].shape[1],frames[0].shape[0]]
        from .models import YOLO26NCNN,DepthAnythingSmall,FastDepth
        if args.model=='apriltag':
            from .vision import MarkerDetector
            detector=MarkerDetector()
            infer=lambda frame: detector.detect(frame,1,0)
            report['inputSize']='native camera resolution'
        elif args.model=='yolo26n':
            infer=YOLO26NCNN(args.assets/'yolo26n_ncnn_model',threads=args.threads)
            report['inputSize']=320
        elif args.model=='depth-anything-v2-small':
            infer=DepthAnythingSmall(args.assets/'depth-anything-v2',args.assets/'depth_anything_v2_vits.pth',size=args.input_size,threads=args.threads)
            report['inputSize']=args.input_size
            tensor,_=infer.model.image2tensor(frames[0],args.input_size)
            report['tensorShape']=list(tensor.shape)
            report['depthScale']='relative inverse depth; not metres'
        elif args.model=='fastdepth':
            infer=FastDepth(args.assets/'fast-depth',args.assets/'fastdepth.pth.tar',threads=args.threads)
            report['inputSize']=224
            report['depthScale']='NYU-trained prediction; metric accuracy unverified here'
        else:
            from .nomad import NoMaDBenchmark
            infer=NoMaDBenchmark(args.assets,threads=args.threads)
            report['inputSize']=96
            report['experimentalOnly']=True
        report['loadSeconds']=time.perf_counter()-started
        for i in range(args.warmup):
            infer(frames[i%len(frames)])
        timings=[]
        for i in range(args.iterations):
            start=time.perf_counter()
            prediction=infer(frames[i%len(frames)])
            elapsed=(time.perf_counter()-start)*1000
            if isinstance(prediction,np.ndarray) and not np.isfinite(prediction).all():
                raise ValueError('Non-finite model output')
            timings.append(elapsed)
            print(f'{args.model}: {i+1}/{args.iterations} {elapsed:.1f} ms',flush=True)
        report.update(status='measured',iterations=len(timings),latencyMs=timings,
                      p50Ms=statistics.median(timings),p95Ms=float(np.percentile(timings,95)),
                      meanFps=1000/statistics.mean(timings))
    except Exception as exc:
        report.update(status='unavailable',error=type(exc).__name__+': '+str(exc))
        print(report['error'],flush=True)
    report['peakRssMiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    thermal=Path('/sys/class/thermal/thermal_zone0/temp')
    report['temperatureC']=int(thermal.read_text())/1000 if thermal.exists() else None
    args.output.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    os.chmod(args.output,0o600)
    print('Saved '+str(args.output),flush=True)


if __name__=='__main__':
    main()
