"""Local marker pose and geometric landmark matching. No inferred metric scale."""
from pathlib import Path
import math
from .mission import Tag


class MarkerDetector:
    def __init__(self, family='DICT_4X4_50', calibration=None, size_m=None):
        import cv2
        from apriltag import apriltag
        self.family, self.calibration, self.size_m = family, calibration, size_m
        native = {'DICT_4X4_50':'tagAruco4x4_50', 'tag36h11':'tag36h11'}[family]
        self.detector = apriltag(native, threads=2, maxhamming=0, decimate=1)
        dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50 if family=='DICT_4X4_50' else cv2.aruco.DICT_APRILTAG_36h11)
        self.validator=cv2.aruco.ArucoDetector(dictionary)

    def detect(self, bgr, frame_id, timestamp):
        import cv2
        import numpy as np
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        detections = self.detector.detect(gray)
        cv_corners,cv_ids,_=self.validator.detectMarkers(gray)
        confirmed={}
        if cv_ids is not None:
            for identity,points in zip(cv_ids.flatten(),cv_corners):
                confirmed.setdefault(int(identity),[]).append(points[0])
        result = []
        counts = {}
        for detection in detections:
            identity = int(detection['id'])
            counts[identity] = counts.get(identity, 0)+1
        for detection in detections:
            identity = int(detection['id'])
            if counts[identity] != 1 or detection['hamming'] != 0:
                continue  # Duplicate IDs or corrected bits cannot verify delivery.
            corners = np.asarray(detection['lb-rb-rt-lt'], dtype=np.float64)
            lengths=[np.linalg.norm(corners[i]-corners[(i+1)%4]) for i in range(4)]
            if min(lengths)<30 or min(lengths)/max(lengths)<.45 or detection['margin']<30:
                continue
            validators=confirmed.get(identity,[])
            if len(validators)!=1:
                continue
            # Require both decoders to locate the same square; corner ordering
            # depends on marker rotation, so compare nearest-corner distances.
            mismatch=np.linalg.norm(corners[:,None,:]-validators[0][None,:,:],axis=2).min(axis=1).max()
            if mismatch>3:
                continue
            distance = error = None
            if self.calibration and self.size_m:
                if list(self.calibration['image_size']) != [bgr.shape[1], bgr.shape[0]]:
                    raise ValueError('Calibration resolution differs from camera frame')
                k = np.asarray(self.calibration['matrix'], dtype=np.float64)
                distortion = np.asarray(self.calibration['distortion'], dtype=np.float64)
                s = self.size_m/2
                # AprilTag corners LB,RB,RT,LT -> OpenCV IPPE LT,RT,RB,LB.
                image_points = corners[[3,2,1,0]]
                object_points = np.array([[-s,s,0],[s,s,0],[s,-s,0],[-s,-s,0]], dtype=np.float64)
                _, rotations, translations, _ = cv2.solvePnPGeneric(object_points, image_points, k, distortion, flags=cv2.SOLVEPNP_IPPE_SQUARE)
                solutions = []
                for rotation, translation in zip(rotations, translations):
                    projected, _ = cv2.projectPoints(object_points, rotation, translation, k, distortion)
                    rms = float(np.sqrt(np.mean(np.sum((projected.reshape(4,2)-image_points)**2, axis=1))))
                    if translation[2,0] > 0 and math.isfinite(rms):
                        solutions.append((rms,float(translation[2,0])))
                solutions.sort()
                if solutions and (len(solutions)==1 or solutions[1][0]-solutions[0][0] > .2):
                    error, distance = solutions[0]
            result.append(Tag(self.family,identity,frame_id,timestamp,
                              float(corners[:,0].mean())/bgr.shape[1]*2-1,distance,error))
        return result


class LandmarkMatcher:
    """ORB + ratio test + RANSAC; ambiguous places remain unlocalized."""
    def __init__(self):
        import cv2
        self.cv = cv2
        self.orb = cv2.ORB_create(nfeatures=1200)

    def features(self, frame):
        return self.orb.detectAndCompute(self.cv.cvtColor(frame,self.cv.COLOR_BGR2GRAY), None)

    def match(self, frame, landmarks):
        import numpy as np
        keys, desc = self.features(frame)
        if desc is None:
            return None, 0, 0
        scores = []
        matcher = self.cv.BFMatcher(self.cv.NORM_HAMMING)
        for node, filename in landmarks.items():
            reference = self.cv.imread(str(filename))
            if reference is None:
                continue
            refkeys, refdesc = self.features(reference)
            if refdesc is None or len(refdesc)<2:
                continue
            pairs = matcher.knnMatch(desc,refdesc,k=2)
            good = [pair[0] for pair in pairs if len(pair)==2 and pair[0].distance < .7*pair[1].distance]
            if len(good)<20:
                continue
            src = np.float32([keys[m.queryIdx].pt for m in good])
            dst = np.float32([refkeys[m.trainIdx].pt for m in good])
            h, mask = self.cv.findHomography(src,dst,self.cv.RANSAC,3)
            if h is None or mask is None:
                continue
            inliers = int(mask.sum())
            # Reject small logos/screens which match but do not locate the robot.
            selected = src[mask.ravel().astype(bool)]
            coverage = self.cv.contourArea(self.cv.convexHull(selected))/(frame.shape[0]*frame.shape[1])
            if inliers<20 or coverage < .15:
                continue
            score = min(1,inliers/40)*inliers/len(good)
            shift = float(np.median(dst[:,0]/reference.shape[1]-src[:,0]/frame.shape[1]))
            scores.append((score,node,shift))
        scores.sort(reverse=True)
        if not scores or scores[0][0]<.75 or (len(scores)>1 and scores[0][0]-scores[1][0]<.15):
            return None, 0, 0
        score,node,shift = scores[0]
        return node,score,shift
