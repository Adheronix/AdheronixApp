"""Local ArUco tracking. Camera observations never leave the Raspberry Pi."""
import math
import threading
import time


def steering(observation, desired, now, distance, distance_time):
    """Fail closed; apparent marker size is relative, not a metre estimate."""
    if not observation or now - observation['time'] > 0.35:
        return 'stop', 'Tag not visible — stopped'
    x, size = observation['x'], observation['size']
    if not all(math.isfinite(v) for v in (x, size, desired)) or not 0.02 <= size <= 0.6:
        return 'stop', 'Tag outside tracking range — stopped'
    if distance is None or not math.isfinite(distance) or now - distance_time > 0.6:
        return 'stop', 'Obstacle sensor unavailable — stopped'
    if distance < 35:
        return 'stop', 'Obstacle nearby — stopped'
    if size >= desired * 0.95:
        return 'stop', 'At the selected distance'
    if abs(x) > 0.18:
        return ('right' if x > 0 else 'left'), 'Turning toward tag'
    return 'forward', 'Following visible tag'


class TagFollower:
    def __init__(self, box):
        self.box = box
        self.lock = threading.RLock()
        self.observation = None
        self.camera_ready = False
        self.error = 'Starting camera'
        self.active = False
        self.confirmed = False
        self.deadline = 0
        self.desired = None
        self.reason = 'Show the target to the camera'
        self.marker_id = int(box.config.get('follow_tag_id', 23))
        if not 0 <= self.marker_id < 50:
            raise ValueError('follow_tag_id must be between 0 and 49')

    def target(self):
        import cv2
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        if hasattr(cv2.aruco, 'generateImageMarker'):
            marker = cv2.aruco.generateImageMarker(dictionary, self.marker_id, 60)
        else:
            marker = cv2.aruco.drawMarker(dictionary, self.marker_id, 60)
        return {'dictionary': 'DICT_4X4_50', 'id': self.marker_id,
                'cells': [[int(marker[y * 10 + 5, x * 10 + 5] == 0) for x in range(6)] for y in range(6)]}

    def state(self):
        with self.lock:
            seen = bool(self.observation and time.monotonic() - self.observation['time'] <= 0.35)
            verified = bool(self.box.config.get('wheel_map_verified'))
            reason = self.error if not self.camera_ready else self.reason
            distance = self.box.distance_cm
            clear = distance is not None and math.isfinite(distance) and distance >= 35 and time.monotonic() - self.box.distance_time <= 0.6
            if not verified:
                reason = 'Verify wheel positions and forward directions before following'
            elif self.camera_ready and not clear:
                reason = 'Front sensor has no clear, fresh reading — following unavailable'
            return {'available': self.camera_ready and verified and clear, 'active': self.active,
                    'cameraReady': self.camera_ready, 'tagVisible': seen, 'tagId': self.marker_id,
                    'referenceSupported': True, 'referenceSet': self.desired is not None,
                    'reason': reason, 'target': 'ArUco 4x4 tag ' + str(self.marker_id)}

    def stop(self, reason='Following stopped'):
        with self.lock:
            self.active = False
            self.confirmed = False
            self.deadline = 0
            self.reason = reason

    def clear_reference(self):
        with self.lock:
            self.desired = None

    def set_distance(self):
        with self.lock:
            now = time.monotonic()
            if not self.camera_ready:
                raise ValueError(self.error)
            if not self.box.config.get('wheel_map_verified'):
                raise ValueError('Verify wheel positions and forward directions first')
            if not self.observation or now - self.observation['time'] > 0.35:
                raise ValueError('Show the tag clearly to the camera first')
            if abs(self.observation['x']) > 0.18 or not 0.035 <= self.observation['size'] <= 0.35:
                raise ValueError('Centre the tag at a comfortable following distance first')
            _, reason = steering(self.observation, self.observation['size'], now,
                                 self.box.distance_cm, self.box.distance_time)
            if reason != 'At the selected distance':
                raise ValueError(reason)
            # Save image size separately from starting: a fixed wall target must be
            # approachable from farther back without redefining its stopping distance.
            self.desired = self.observation['size']

    def begin(self):
        with self.lock:
            now = time.monotonic()
            if self.desired is None:
                self.set_distance()
            if not self.camera_ready or not self.box.config.get('wheel_map_verified'):
                raise ValueError('Camera and verified wheels must be ready')
            if not self.observation or now - self.observation['time'] > 0.35:
                raise ValueError('Show the tag clearly to the camera first')
            if abs(self.observation['x']) > 0.18 or not 0.02 <= self.observation['size'] <= 0.6:
                raise ValueError('Centre the visible tag before starting')
            # Validate sensor freshness even if a previously saved reference is used.
            _, reason = steering(self.observation, self.observation['size'], now,
                                 self.box.distance_cm, self.box.distance_time)
            if reason != 'At the selected distance':
                raise ValueError(reason)
            self.active = True
            self.confirmed = False
            self.deadline = now + 0.6
            self.reason = 'At the selected distance'

    def heartbeat(self):
        with self.lock:
            if not self.active or time.monotonic() >= self.deadline:
                self.stop('App connection lost — stopped')
                raise ValueError('Start following again')
            self.deadline = time.monotonic() + 0.6
            self.confirmed = True

    def tick(self):
        with self.lock:
            if not self.active:
                return
            now = time.monotonic()
            motor = self.box.motor
            if now >= self.deadline or not motor or not motor.ready or not motor.armed:
                self.stop('App or wheel controller disconnected — stopped')
                if motor:
                    motor.stop()
                return
            if not self.confirmed:
                motor.command('stop')
                return
            direction, self.reason = steering(self.observation, self.desired, now,
                                              self.box.distance_cm, self.box.distance_time)
            # Never search blindly or reverse. Losing the tag requires a fresh start.
            if direction == 'stop' and self.reason != 'At the selected distance':
                self.stop(self.reason)
                motor.stop()
            else:
                motor.command(direction, now)

    def camera_loop(self):
        camera = None
        try:
            import cv2
            from picamera2 import Picamera2
            from libcamera import Transform
            rotation = self.box.config.get('camera_rotation', 0)
            if type(rotation) is not int or rotation not in (0, 180):
                raise ValueError('camera_rotation must be 0 or 180')
            dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
            detector = cv2.aruco.ArucoDetector(dictionary) if hasattr(cv2.aruco, 'ArucoDetector') else None
            camera = Picamera2()
            camera.configure(camera.create_video_configuration(main={'size': (1280, 720), 'format': 'RGB888'},
                                                               transform=Transform(hflip=rotation == 180, vflip=rotation == 180),
                                                               controls={'FrameRate': 15}))
            if 'AfMode' in camera.camera_controls:
                from libcamera import controls
                camera.set_controls({'AfMode': controls.AfModeEnum.Continuous})
            camera.start()
            self.camera_ready = True
            self.error = None
            while self.box.running:
                # Time before capture, so a frozen capture cannot refresh an old observation.
                captured = time.monotonic()
                frame = camera.capture_array('main')
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                corners, ids, _ = detector.detectMarkers(gray) if detector else cv2.aruco.detectMarkers(gray, dictionary)
                matches = [] if ids is None else [i for i, value in enumerate(ids.flatten()) if int(value) == self.marker_id]
                observation = None
                if len(matches) == 1:
                    points = corners[matches[0]][0]
                    lengths = [math.dist(points[i], points[(i + 1) % 4]) for i in range(4)]
                    if min(lengths) / max(lengths) > 0.45:
                        observation = {'x': float(points[:, 0].mean()) / frame.shape[1] * 2 - 1,
                                       'size': sum(lengths) / 4 / frame.shape[1], 'time': captured}
                with self.lock:
                    self.observation = observation
                time.sleep(0.01)
        except Exception as exc:
            self.camera_ready = False
            self.error = 'Camera tracking unavailable: ' + type(exc).__name__
        finally:
            with self.lock:
                self.observation = None
                self.camera_ready = False
            if camera:
                camera.close()
