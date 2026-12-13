"""Live offline observation sidecar. Deliberately has no motor/lock integration."""
import argparse
import json
import os
from pathlib import Path
import time


def save(path, value):
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    temp=path.with_suffix('.tmp')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w') as output: json.dump(value,output,allow_nan=False)
    temp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--frame',type=Path,default=Path('/dev/shm')/('medibox-'+str(os.getuid()))/'camera.packet')
    parser.add_argument('--assets',type=Path,required=True)
    parser.add_argument('--status',type=Path,required=True)
    parser.add_argument('--map',type=Path,required=True)
    parser.add_argument('--bed',default='Bed 1')
    parser.add_argument('--calibration',type=Path)
    parser.add_argument('--seconds',type=float,default=60)
    parser.add_argument('--motor-battery-off',action='store_true',required=True)
    args=parser.parse_args()
    if not 0<args.seconds<=3600: parser.error('Duration must be 0–3600 seconds')
    import socket
    from .benchmark import deny_network
    socket.socket.connect=deny_network; socket.socket.connect_ex=deny_network; socket.create_connection=deny_network
    import cv2
    cv2.setNumThreads(2)
    from .frame_bus import read_frame
    from .map_store import MapStore
    from .mission import Mission
    from .models import YOLO26NCNN
    from .vision import MarkerDetector,LandmarkMatcher
    from .safety import Evidence,SafetyController,fresh
    memory=MapStore(args.map)
    mission=None
    try:
        mission=Mission(memory,'observation-'+str(time.monotonic_ns()),args.bed)
    except ValueError:
        pass  # No pretend route/bed association; display the missing setup gate.
    calibration=json.loads(args.calibration.read_text()) if args.calibration else None
    detector=MarkerDetector(calibration=calibration,size_m=mission.bed['size_m'] if mission else .12)
    semantic=YOLO26NCNN(args.assets/'yolo26n_ncnn_model')
    matcher=LandmarkMatcher()
    policy=SafetyController()
    previous=0
    end=time.monotonic()+args.seconds
    index=0
    try:
        while time.monotonic()<end:
            try:
                metadata,frame=read_frame(args.frame)
                captured=metadata['camera_time']
                now=time.monotonic()
                if not fresh(captured,now,.35): raise ValueError('Camera handoff stale')
                if calibration and (not metadata.get('focus_locked') or metadata.get('lens_position') is None
                        or abs(metadata['lens_position']-calibration['lens_position'])>=.05):
                    raise ValueError('Camera focus does not match calibration; pose unavailable')
                if captured==previous:
                    time.sleep(.02); continue
                previous=captured; index+=1
                tags=detector.detect(frame,index,captured)
                objects=semantic(frame)
                node,confidence,shift=matcher.match(frame,memory.landmarks())
                person=any(d['category']==0 and d['box'][0]<frame.shape[1]*.7 and d['box'][2]>frame.shape[1]*.3 for d in objects)
                target=[t for t in tags if mission and (t.family,t.identity)==(mission.bed['family'],mission.bed['tag'])]
                proposal=mission.step(time.monotonic(),node,confidence,target[0] if len(target)==1 else None,blocked=person) if mission else dict(direction='stop',pwm=0)
                evidence=Evidence(captured,metadata['range_time'],metadata['range_cm'],captured,confidence,0,person_in_path=person)
                output=policy.authorize(evidence,time.monotonic(),proposal['direction'],proposal['pwm'])
                state=mission.status() if mission else dict(state='SETUP_REQUIRED',reason='Teach route and associate Bed 1 with a landmark; calibrate camera')
                state['accessAuthorized']=False
                save(args.status,dict(mode='observation-only',motorsEnabled=False,updatedMonotonic=time.monotonic(),
                    frame=index,tagIds=[t.identity for t in tags],objects=objects,node=node,localizationConfidence=confidence,
                    distanceCm=metadata['range_cm'],proposal=proposal,output=list(output),**state))
            except Exception as exc:
                if mission: mission.stop('Perception or sensor fault')
                save(args.status,dict(mode='observation-only',motorsEnabled=False,state='STOPPED',
                    updatedMonotonic=time.monotonic(),reason=str(exc),accessAuthorized=False))
                time.sleep(.1)
    finally:
        memory.close()
        save(args.status,dict(mode='observation-only',motorsEnabled=False,state='STOPPED',
            updatedMonotonic=time.monotonic(),reason='Observation ended',accessAuthorized=False))


if __name__=='__main__': main()
