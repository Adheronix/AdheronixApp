"""Offline camera calibration from diverse stationary checkerboard photographs."""
import argparse
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--images',type=Path,required=True)
    parser.add_argument('--columns',type=int,default=9,help='Internal checkerboard corners')
    parser.add_argument('--rows',type=int,default=6)
    parser.add_argument('--square-m',type=float,required=True)
    parser.add_argument('--lens-position',type=float,required=True,help='Fixed camera lens position used for every photograph and operation')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    import cv2
    import numpy as np
    if (not 3<=args.columns<=20 or not 3<=args.rows<=20 or not .001<=args.square_m<=.2
            or not np.isfinite(args.lens_position) or not 0<=args.lens_position<=32):
        parser.error('Invalid board dimensions')
    board=np.zeros((args.columns*args.rows,3),np.float32)
    board[:,:2]=np.mgrid[0:args.columns,0:args.rows].T.reshape(-1,2)*args.square_m
    objects,images=[],[]
    resolution=None
    for path in sorted(args.images.glob('*.png')):
        frame=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
        if frame is None: continue
        if resolution and resolution != frame.shape[::-1]:
            raise ValueError('Calibration photographs must share the operational resolution')
        resolution=frame.shape[::-1]
        found,corners=cv2.findChessboardCornersSB(frame,(args.columns,args.rows))
        if found:
            objects.append(board.copy()); images.append(corners)
    if len(images)<12:
        raise ValueError('At least 12 valid, diverse checkerboard poses required')
    centers=np.array([corners.reshape(-1,2).mean(axis=0) for corners in images])
    areas=[cv2.contourArea(cv2.convexHull(corners)) for corners in images]
    if (np.ptp(centers[:,0])<resolution[0]*.25 or np.ptp(centers[:,1])<resolution[1]*.25
            or min(areas)<=0 or max(areas)/min(areas)<1.8):
        raise ValueError('Board poses need wider image coverage and different distances')
    rms,k,distortion,_,_,uncertainty,_,_=cv2.calibrateCameraExtended(objects,images,resolution,None,None)
    if not np.isfinite(k).all() or not np.isfinite(distortion).all() or rms>1:
        raise ValueError(f'Calibration error too high ({rms:.2f}px); collect clearer diverse poses')
    if (not .3*resolution[0]<k[0,0]<3*resolution[0] or not .3*resolution[0]<k[1,1]<3*resolution[0]
            or not .25*resolution[0]<k[0,2]<.75*resolution[0]
            or not .25*resolution[1]<k[1,2]<.75*resolution[1]
            or not np.isfinite(uncertainty).all()
            or uncertainty[0,0]/k[0,0]>.1 or uncertainty[1,0]/k[1,1]>.1):
        raise ValueError('Camera calibration is ill-conditioned; collect more tilted board views')
    args.output.write_text(json.dumps(dict(image_size=list(resolution),matrix=k.tolist(),distortion=distortion.ravel().tolist(),
        rms_px=rms,lens_position=args.lens_position,views=len(images)),indent=2)+'\n')
    args.output.chmod(0o600)
    print(f'Calibration saved: {len(images)} views, {rms:.3f}px RMS. Validate on held-out poses before driving.')


if __name__=='__main__': main()
