"""Capture private stationary benchmark frames; briefly pause and restore MediBox."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--count',type=int,default=10)
    parser.add_argument('--motor-battery-off',action='store_true',required=True)
    args=parser.parse_args()
    if not 1<=args.count<=100:
        parser.error('Count must be 1–100')
    import cv2
    from picamera2 import Picamera2
    from libcamera import Transform
    args.output.mkdir(parents=True,exist_ok=True,mode=0o700)
    active=subprocess.run(['systemctl','--user','is-active','--quiet','medibox']).returncode==0
    camera=None
    try:
        if active:
            subprocess.run(['systemctl','--user','stop','medibox'],check=True)
        camera=Picamera2()
        camera.configure(camera.create_still_configuration(main={'size':(1280,720),'format':'RGB888'},transform=Transform(hflip=True,vflip=True)))
        camera.start()
        time.sleep(2)
        for i in range(args.count):
            frame=camera.capture_array('main')
            target=args.output/f'frame-{i:03d}.png'
            if not cv2.imwrite(str(target),frame):
                raise RuntimeError('Frame save failed')
            os.chmod(target,0o600)
            time.sleep(.15)
        print(f'Captured {args.count} private frames; stationary scene, not an accuracy dataset')
    finally:
        if camera:
            camera.close()
        if active:
            subprocess.run(['systemctl','--user','start','medibox'],check=True)


if __name__=='__main__':
    main()
