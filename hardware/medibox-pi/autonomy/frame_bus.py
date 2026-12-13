"""Atomic private local camera handoff; timestamps are captured, not inference time."""
import json
import os
from pathlib import Path
import struct


class FramePublisher:
    def __init__(self, path):
        self.path=Path(path)
        self.path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
        self.last=0

    def offer(self, frame, timestamp, distance_cm, distance_time, *, lens_position=None, focus_locked=False):
        if timestamp-self.last < .2:
            return
        import cv2
        ok,encoded=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,85])
        if not ok: raise RuntimeError('Camera handoff encoding failed')
        metadata=json.dumps(dict(camera_time=timestamp,range_cm=distance_cm,range_time=distance_time,
                                 lens_position=lens_position,focus_locked=focus_locked),allow_nan=False).encode()
        temporary=self.path.with_suffix('.tmp')
        fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
        with os.fdopen(fd,'wb') as output:
            output.write(struct.pack('!I',len(metadata))+metadata+encoded.tobytes())
        temporary.replace(self.path)
        self.last=timestamp


def read_frame(path):
    import cv2
    import numpy as np
    body=Path(path).read_bytes()
    if len(body)<4 or len(body)>8_000_000: raise ValueError('Invalid frame packet')
    length=struct.unpack('!I',body[:4])[0]
    if not 0<length<1024: raise ValueError('Invalid metadata length')
    metadata=json.loads(body[4:4+length])
    frame=cv2.imdecode(np.frombuffer(body[4+length:],dtype=np.uint8),cv2.IMREAD_COLOR)
    if frame is None: raise ValueError('Invalid camera image')
    return metadata,frame
