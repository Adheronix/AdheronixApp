"""Teach an offline map or replay a mission in observation mode. No actuation."""
import argparse
import json
from pathlib import Path
from .map_store import MapStore
from .mission import Mission
from .safety import Evidence,SafetyController


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--map',type=Path,required=True)
    sub=parser.add_subparsers(dest='command',required=True)
    teach=sub.add_parser('teach-node')
    teach.add_argument('node')
    teach.add_argument('image',type=Path)
    edge=sub.add_parser('teach-edge')
    edge.add_argument('source'); edge.add_argument('destination')
    edge.add_argument('seconds',type=float)
    edge.add_argument('direction',choices=['forward','left','right'])
    edge.add_argument('--operator-validated',action='store_true')
    bed=sub.add_parser('assign-bed')
    bed.add_argument('bed'); bed.add_argument('node'); bed.add_argument('tag',type=int)
    bed.add_argument('--size-m',type=float,required=True)
    replay=sub.add_parser('replay')
    replay.add_argument('bed'); replay.add_argument('mission')
    replay.add_argument('--frames',type=Path,required=True)
    replay.add_argument('--calibration',type=Path)
    replay.add_argument('--assets',type=Path,required=True)
    replay.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    memory=MapStore(args.map)
    try:
        if args.command=='teach-node':
            import cv2
            if cv2.imread(str(args.image)) is None:
                raise ValueError('Landmark image unavailable')
            memory.teach_node(args.node,args.image.resolve())
        elif args.command=='teach-edge':
            memory.teach_edge(args.source,args.destination,args.seconds,args.direction,validated=args.operator_validated)
        elif args.command=='assign-bed':
            memory.assign_bed(args.bed,args.node,'DICT_4X4_50',args.tag,args.size_m)
        else:
            import socket
            from .benchmark import deny_network
            socket.socket.connect=deny_network
            socket.create_connection=deny_network
            import cv2
            from .vision import LandmarkMatcher,MarkerDetector
            from .models import YOLO26NCNN
            mission=Mission(memory,args.mission,args.bed)
            matcher=LandmarkMatcher()
            calibration=json.loads(args.calibration.read_text()) if args.calibration else None
            detector=MarkerDetector(mission.bed['family'],calibration,mission.bed['size_m'])
            semantic=YOLO26NCNN(args.assets/'yolo26n_ncnn_model')
            policy=SafetyController()  # No CLI flag can enable motors.
            records=[]
            for i,path in enumerate(sorted(args.frames.glob('*.png'))):
                frame=cv2.imread(str(path))
                if frame is None: raise ValueError('Invalid frame')
                now=100+i*.1  # Replay time, never treated as live hardware evidence.
                node,confidence,shift=matcher.match(frame,memory.landmarks())
                tags=detector.detect(frame,i,now)
                correct=[t for t in tags if t.identity==mission.bed['tag']]
                objects=semantic(frame)
                person=any(d['category']==0 and d['box'][0]<frame.shape[1]*.7 and d['box'][2]>frame.shape[1]*.3 for d in objects)
                proposal=mission.step(now,node,confidence,correct[0] if len(correct)==1 else None,blocked=person)
                # Replay has no live sonar, supervisor or controller. Never fabricate them.
                evidence=Evidence(now,0,None,now,confidence,0,person_in_path=person)
                authorized=policy.authorize(evidence,now,proposal['direction'],proposal['pwm'])
                records.append(dict(frame=i,node=node,confidence=confidence,visualShift=shift,objects=objects,
                                    proposal=proposal,output=authorized,**mission.status()))
            args.output.write_text(json.dumps(dict(mode='observation-only',records=records),indent=2)+'\n')
            args.output.chmod(0o600)
            print('Recorded proposals; no motor or lock interface exists in replay')
    finally:
        memory.close()


if __name__=='__main__':
    main()
