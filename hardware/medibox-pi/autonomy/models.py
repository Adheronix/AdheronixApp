"""Optional offline CPU inference. Model artifacts must already exist locally."""
from pathlib import Path
import sys


def artifact(path):
    path = Path(path).resolve()
    if not path.exists():
        raise FileNotFoundError('Provision local model artifact first: '+str(path))
    return path


class YOLO26NCNN:
    def __init__(self, path, size=320, threads=2):
        import ncnn
        self.ncnn, self.size = ncnn, size
        path = artifact(path)
        self.net = ncnn.Net()
        self.net.opt.use_vulkan_compute = False
        self.net.opt.num_threads = threads
        if self.net.load_param(str(path/'model.ncnn.param')) or self.net.load_model(str(path/'model.ncnn.bin')):
            raise ValueError('Invalid NCNN artifact')

    def __call__(self, frame):
        import cv2
        import numpy as np
        h,w = frame.shape[:2]
        scale = min(self.size/w,self.size/h)
        rw,rh = round(w*scale),round(h*scale)
        left,top = (self.size-rw)//2,(self.size-rh)//2
        padded = cv2.copyMakeBorder(cv2.resize(frame,(rw,rh)),top,self.size-rh-top,left,self.size-rw-left,cv2.BORDER_CONSTANT,value=(114,114,114))
        mat = self.ncnn.Mat.from_pixels(padded,self.ncnn.Mat.PixelType.PIXEL_BGR2RGB,self.size,self.size)
        mat.substract_mean_normalize([], [1/255]*3)
        with self.net.create_extractor() as ex:
            if ex.input('in0',mat):
                raise ValueError('Unexpected NCNN input name')
            status, output = ex.extract('out0')
            if status:
                raise ValueError('Unexpected NCNN output name')
            raw = np.asarray(output).copy()
        # Official NCNN export may disable end-to-end and emit 84 x N
        # (xywh + 80 class scores). Decode and class-aware NMS in that case.
        if raw.ndim == 2 and raw.shape[0] == 84:
            rows=raw.T
            boxes=rows[:,:4].copy()
            boxes[:,:2]-=boxes[:,2:]/2
            categories=rows[:,4:].argmax(axis=1)
            scores=rows[:,4:].max(axis=1)
            selected=cv2.dnn.NMSBoxesBatched(boxes.tolist(),scores.tolist(),categories.tolist(),.4,.45)
            raw=np.array([[*boxes[i,:2],*(boxes[i,:2]+boxes[i,2:]),scores[i],categories[i]] for i in selected],dtype=np.float32).reshape(-1,6)
        if raw.ndim != 2 or raw.shape[1] != 6:
            raise ValueError('Unsupported YOLO26 export output: '+str(raw.shape))
        detections = []
        for row in raw:
            x1,y1,x2,y2,confidence,category = map(float,row)
            if confidence < .4:
                continue
            if not np.isfinite(row).all() or category != int(category) or not 0<=category<80:
                raise ValueError('Invalid semantic output')
            detections.append(dict(category=int(category),confidence=confidence,
                box=[(x1-left)/scale,(y1-top)/scale,(x2-left)/scale,(y2-top)/scale]))
        return detections


class DepthAnythingSmall:
    def __init__(self, source, checkpoint, size=518, threads=2):
        import torch
        sys.path.insert(0,str(artifact(source)))
        from depth_anything_v2.dpt import DepthAnythingV2
        torch.set_num_threads(threads)
        self.torch,self.size = torch,size
        self.model = DepthAnythingV2(encoder='vits',features=64,out_channels=[48,96,192,384])
        self.model.load_state_dict(torch.load(artifact(checkpoint),map_location='cpu',weights_only=True))
        self.model.eval()

    def __call__(self, frame):
        with self.torch.inference_mode():
            return self.model.infer_image(frame,self.size)


class FastDepth:
    def __init__(self, source, checkpoint, threads=2):
        import torch
        # Original author checkpoint is a pickled model. Only provision the
        # author's release, record its SHA256, and never accept uploads here.
        sys.path.insert(0,str(artifact(source)))
        torch.set_num_threads(threads)
        self.torch = torch
        saved = torch.load(artifact(checkpoint),map_location='cpu',weights_only=False)
        self.model = saved['model'].float().eval()

    def __call__(self, frame):
        import cv2
        import numpy as np
        # Match upstream NYU center-crop: resize short edge 250, crop 228x304,
        # then resize to model input. No ImageNet normalization in FastDepth.
        h,w=frame.shape[:2]
        resized=cv2.resize(frame,(round(w*250/h),250))
        if resized.shape[1] < 304:
            raise ValueError('FastDepth requires landscape camera images')
        y,x=(resized.shape[0]-228)//2,(resized.shape[1]-304)//2
        rgb=cv2.cvtColor(cv2.resize(resized[y:y+228,x:x+304],(224,224)),cv2.COLOR_BGR2RGB)
        tensor=self.torch.from_numpy(np.ascontiguousarray(rgb.transpose(2,0,1))).float()[None]/255
        with self.torch.inference_mode():
            return self.model(tensor).squeeze().numpy()
