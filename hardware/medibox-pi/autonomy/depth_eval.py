"""Compare held-out depth accuracy. Relative depth fits use calibration frames only."""
import argparse
import json
from pathlib import Path


def metrics(prediction, truth):
    import numpy as np
    valid=np.isfinite(truth)&(truth>.1)&(truth<10)
    total=int(valid.sum())
    if total<100:
        raise ValueError('Insufficient reference depth')
    covered=valid&np.isfinite(prediction)&(prediction>0)
    # Coverage matters: an all-invalid prediction must never get a good score.
    coverage=float(covered.sum()/total)
    if coverage<.95:
        raise ValueError('Less than 95% valid prediction coverage')
    p,t=prediction[covered],truth[covered]
    return dict(absRel=float(np.mean(np.abs(p-t)/t)),rmseM=float(np.sqrt(np.mean((p-t)**2))),
                delta1=float(np.mean(np.maximum(p/t,t/p)<1.25)),coverage=coverage,pixels=int(covered.sum()))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset',type=Path,required=True,help='JSON rows: rgb, depth (metres .npy), split=calibration|test')
    parser.add_argument('--assets',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    import socket
    from .benchmark import deny_network
    socket.socket.connect=deny_network; socket.create_connection=deny_network
    import cv2
    import numpy as np
    from .models import DepthAnythingSmall,FastDepth
    rows=json.loads(args.dataset.read_text())
    if not any(r['split']=='calibration' for r in rows) or not any(r['split']=='test' for r in rows):
        raise ValueError('Separate calibration and held-out test frames required')
    names=[str(Path(r['rgb']).resolve()) for r in rows]
    if len(names)!=len(set(names)):
        raise ValueError('Calibration/test image overlap')
    report={}
    for name,model in [('depth-anything-v2-small',DepthAnythingSmall(args.assets/'depth-anything-v2',args.assets/'depth_anything_v2_vits.pth')),
                       ('fastdepth',FastDepth(args.assets/'fast-depth',args.assets/'fastdepth.pth.tar'))]:
        predictions=[]
        for row in rows:
            frame=cv2.imread(str(args.dataset.parent/row['rgb']))
            truth=np.load(args.dataset.parent/row['depth'],allow_pickle=False).astype(float)
            if frame is None or truth.shape!=frame.shape[:2]:
                raise ValueError('Aligned RGB and metric reference depth required')
            # Both models evaluated on the same NYU-style central field of view.
            h,w=frame.shape[:2]; rh=250; rw=round(w*rh/h)
            if rw<304: raise ValueError('Landscape frames required')
            full_prediction=model(frame)
            if name=='depth-anything-v2-small':
                full_prediction=cv2.resize(full_prediction,(rw,rh))
                prediction=full_prediction[11:239,(rw-304)//2:(rw+304)//2]
            else:
                prediction=cv2.resize(full_prediction,(304,228))
            reference=cv2.resize(truth,(rw,rh),interpolation=cv2.INTER_NEAREST)[11:239,(rw-304)//2:(rw+304)//2]
            predictions.append((row['split'],prediction,reference))
        scale=None
        if name=='depth-anything-v2-small':
            xs,ys=[],[]
            for split,p,t in predictions:
                if split!='calibration': continue
                mask=np.isfinite(t)&(t>.1)&(t<10)&np.isfinite(p)
                xs.extend(p[mask][::50]); ys.extend((1/t[mask])[::50])
            if len(xs)<100: raise ValueError('Insufficient calibration depths')
            a,b=np.linalg.lstsq(np.column_stack([xs,np.ones(len(xs))]),ys,rcond=None)[0]
            if a<=0: raise ValueError('Invalid inverse-depth scale fit')
            scale=[float(a),float(b)]
        scores=[]
        for split,p,t in predictions:
            if split!='test': continue
            if scale:
                inv=scale[0]*p+scale[1]
                p=np.divide(1,inv,out=np.full_like(inv,np.nan),where=inv>0)
            scores.append(metrics(p,t))
        report[name]=dict(testFrames=len(scores),perFrame=scores,inverseDepthFit=scale,
            meanAbsRel=float(np.mean([s['absRel'] for s in scores])),meanDelta1=float(np.mean([s['delta1'] for s in scores])))
    args.output.write_text(json.dumps(report,indent=2)+'\n')
    args.output.chmod(0o600)


if __name__=='__main__': main()
