"""Run in the Pi benchmark environment with the built AprilTag Python binding."""
import unittest


class VisionTests(unittest.TestCase):
    def test_private_frame_handoff_preserves_capture_time_and_focus_evidence(self):
        from pathlib import Path
        import tempfile
        import numpy as np
        from .frame_bus import FramePublisher,read_frame
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'camera.packet'
            publisher=FramePublisher(path)
            publisher.offer(np.zeros((40,60,3),dtype=np.uint8),100,50,99.9,lens_position=2,focus_locked=True)
            publisher.offer(np.zeros((40,60,3),dtype=np.uint8),100.1,60,100.1)
            metadata,frame=read_frame(path)
            self.assertEqual(metadata['camera_time'],100)
            self.assertEqual(metadata['range_time'],99.9)
            self.assertTrue(metadata['focus_locked'])
            self.assertEqual(frame.shape,(40,60,3))
            self.assertEqual(path.stat().st_mode&0o777,0o600)
    def test_tiny_marker_cannot_verify_destination(self):
        import cv2
        import numpy as np
        from .vision import MarkerDetector
        marker=cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),23,24)
        image=np.full((720,1280),255,np.uint8)
        image[300:324,600:624]=marker
        self.assertEqual(MarkerDetector().detect(cv2.cvtColor(image,cv2.COLOR_GRAY2BGR),1,100),[])
    def test_existing_marker_ids_and_rotations_remain_compatible(self):
        import cv2
        import numpy as np
        from .vision import MarkerDetector
        detector=MarkerDetector()
        dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        for identity in [0,23,49]:
            marker=cv2.aruco.generateImageMarker(dictionary,identity,240)
            for rotation in range(4):
                image=np.full((720,1280),255,np.uint8)
                image[240:480,520:760]=np.rot90(marker,rotation)
                detections=detector.detect(cv2.cvtColor(image,cv2.COLOR_GRAY2BGR),1,100)
                self.assertEqual([d.identity for d in detections],[identity])
                self.assertIsNone(detections[0].distance_m)

    def test_duplicate_marker_identity_cannot_verify_destination(self):
        import cv2
        import numpy as np
        from .vision import MarkerDetector
        marker=cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),23,180)
        image=np.full((720,1280),255,np.uint8)
        image[200:380,200:380]=marker
        image[200:380,800:980]=marker
        self.assertEqual(MarkerDetector().detect(cv2.cvtColor(image,cv2.COLOR_GRAY2BGR),1,100),[])

    def test_calibrated_pose_on_synthetic_perspective_marker(self):
        import cv2
        import numpy as np
        from .vision import MarkerDetector
        k=np.array([[800.,0,640],[0,800,360],[0,0,1]])
        points=np.array([[-.06,.06,0],[.06,.06,0],[.06,-.06,0],[-.06,-.06,0]])
        projected,_=cv2.projectPoints(points,np.array([2.6,.15,.1]),np.array([.02,.01,.65]),k,np.zeros(5))
        marker=cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),23,240)
        transform=cv2.getPerspectiveTransform(np.float32([[0,0],[239,0],[239,239],[0,239]]),projected.reshape(4,2).astype(np.float32))
        image=cv2.warpPerspective(marker,transform,(1280,720),flags=cv2.INTER_NEAREST,borderValue=255)
        detector=MarkerDetector(calibration=dict(matrix=k.tolist(),distortion=[0]*5,image_size=[1280,720]),size_m=.12)
        tags=detector.detect(cv2.cvtColor(image,cv2.COLOR_GRAY2BGR),1,100)
        self.assertEqual(len(tags),1)
        self.assertIsNotNone(tags[0].distance_m)
        self.assertAlmostEqual(tags[0].distance_m,.65,delta=.02)
        self.assertLess(tags[0].reprojection_px,2)


if __name__=='__main__': unittest.main()
