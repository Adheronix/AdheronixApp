"""Local ArUco tracking. Camera observations never leave the Raspberry Pi."""
import math
import threading
import time
from distance_filter import DISTANCE_STALE_SECONDS, FOLLOW_STOP_CM

SEARCH_SECONDS = 8.0
SEARCH_SETTLE_SECONDS = 0.3


def range_error(now, distance, distance_time):
    if distance is None or not math.isfinite(distance) or now - distance_time > DISTANCE_STALE_SECONDS:
        return 'Obstacle sensor unavailable — stopped'
    if distance < FOLLOW_STOP_CM:
        return 'Obstacle nearby — stopped'
    return None


def tracking_error(observation, now, distance, distance_time):
    if not observation or now - observation['time'] > 0.35:
        return 'Tag not visible — stopped'
    x, size = observation['x'], observation['size']
    if not all(math.isfinite(v) for v in (x, size)) or abs(x) > 1 or not 0.02 <= size <= 0.6:
        return 'Tag outside tracking range — stopped'
    return range_error(now, distance, distance_time)


def steering(observation, desired, now, distance, distance_time):
    """Fail closed; apparent marker size is relative, not a metre estimate."""
    error = tracking_error(observation, now, distance, distance_time)
    if error:
        return 'stop', error
    if not math.isfinite(desired):
        return 'stop', 'Tag outside tracking range — stopped'
    x, size = observation['x'], observation['size']
    # Align in place even when starting at the selected stopping distance.
    if abs(x) > 0.18:
        return ('right' if x > 0 else 'left'), 'Turning toward tag'
    if size >= desired * 0.95:
        return 'stop', 'At the selected distance'
    return 'forward', 'Following visible tag'


class TagFollower:
    def __init__(self, box):
        self.box = box
        self.lock = threading.RLock()
        self.observation = None
        self.camera_ready = False
        self.frame_time = 0
        self.match_count = 0
        self.error = 'Starting camera'
        self.active = False
        self.confirmed = False
        self.deadline = 0
        self.desired = None
        self.search_enabled = False
        self.phase = 'idle'
        self.search_started = None
        self.search_direction = 'right'
        self.last_x = 0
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

    def target_page(self):
        cells = ''.join('<span class="cell ' + ('black' if value else 'white') + '"></span>'
                        for row in self.target()['cells'] for value in row)
        return '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>MediBox tracking code</title><style>
:root{--cell:min(8vw,9vh,90px)}*{box-sizing:border-box}
body{margin:0;min-height:100svh;background:white;color:#163b43;font:16px system-ui;
display:flex;flex-direction:column;align-items:center;justify-content:center;gap:12px;padding:12px}
h1{font-size:22px;margin:0}p{margin:0;text-align:center;max-width:650px}
.margin{padding:var(--cell);background:white}.code{display:grid;grid-template-columns:repeat(6,var(--cell))}
.cell{width:var(--cell);height:var(--cell)}.black{background:#000}.white{background:#fff}
button{padding:12px 20px;border-radius:12px;border:1px solid #177c87;background:#e5f6f7;color:#163b43;font:inherit}
@media print{h1,p,button{display:none}:root{--cell:20mm}}
</style><h1>MediBox tracking code {{TAG}}</h1>
<div class="margin"><div class="code" aria-label="ArUco tracking code {{TAG}}">{{CELLS}}</div></div>
<p>Control the robot from your paired phone. Show one copy of this code to the camera.</p>
<p>Set the stopping distance for this screen before using Search &amp; Follow.</p>
<button onclick="document.documentElement.requestFullscreen?.()">Full screen</button>
</html>'''.replace('{{CELLS}}', cells).replace('{{TAG}}', str(self.marker_id))

    def state(self):
        with self.lock:
            now = time.monotonic()
            camera_live = self.camera_ready and now - self.frame_time <= 0.35
            seen = bool(self.observation and time.monotonic() - self.observation['time'] <= 0.35)
            verified = bool(self.box.config.get('wheel_map_verified'))
            reason = self.error if not self.camera_ready else self.reason
            distance = self.box.distance_cm
            distance_fresh = distance is not None and math.isfinite(distance) and time.monotonic() - self.box.distance_time <= DISTANCE_STALE_SECONDS
            clear = distance_fresh and distance >= FOLLOW_STOP_CM
            if not verified:
                reason = 'Verify wheel positions and forward directions before following'
            elif self.camera_ready and not clear:
                reason = ('Obstacle closer than 35 cm — following stopped' if distance_fresh
                          else 'Front sensor has no fresh reading — following unavailable')
            if self.camera_ready and not camera_live:
                reason = 'Waiting for fresh camera frames'
            observation_only = bool(self.box.config.get('autonomy_observation', False))
            if observation_only:
                reason = 'Navigation observation mode: all driving is disabled'
            return {'available': camera_live and verified and clear and not observation_only, 'active': self.active,
                    'cameraReady': camera_live, 'tagVisible': seen, 'tagId': self.marker_id,
                    'referenceSupported': True, 'referenceSet': self.desired is not None,
                    'searchSupported': bool(self.box.config.get('supervised_search_bench', False)),
                    'searchActive': self.active and self.search_enabled,
                    'phase': self.phase, 'searchLimitSeconds': SEARCH_SECONDS,
                    'reason': reason, 'target': 'ArUco 4x4 tag ' + str(self.marker_id)}

    def stop(self, reason='Following stopped'):
        with self.lock:
            self.active = False
            self.confirmed = False
            self.deadline = 0
            self.search_enabled = False
            self.phase = 'idle'
            self.search_started = None
            self.reason = reason

    def halt(self, reason):
        self.stop(reason)
        if self.box.motor:
            self.box.motor.stop()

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
            if not 0.035 <= self.observation['size'] <= 0.35:
                raise ValueError('Keep the whole tag visible at a comfortable following distance')
            error = tracking_error(self.observation, now, self.box.distance_cm, self.box.distance_time)
            if error:
                raise ValueError(error)
            # Save image size separately from starting: a fixed wall target must be
            # approachable from farther back without redefining its stopping distance.
            self.desired = self.observation['size']
            self.last_x = self.observation['x']

    def begin(self, search=False):
        with self.lock:
            now = time.monotonic()
            if type(search) is not bool:
                raise ValueError('Search mode must be true or false')
            if search and not self.box.config.get('supervised_search_bench', False):
                raise ValueError('Free-turn search is restricted to a supervised lifted-wheel bench; use taught navigation viewpoints')
            if self.desired is None:
                if search and (not self.observation or now - self.observation['time'] > 0.35):
                    raise ValueError('Show the code once and set a stopping distance before searching')
                self.set_distance()
            if not self.camera_ready or now - self.frame_time > 0.35 or not self.box.config.get('wheel_map_verified'):
                raise ValueError('Camera and verified wheels must be ready')
            if not search and (not self.observation or now - self.observation['time'] > 0.35):
                raise ValueError('Show the tag clearly to the camera first')
            # Validate sensor freshness even if a previously saved reference is used.
            error = (range_error(now, self.box.distance_cm, self.box.distance_time) if search
                     else tracking_error(self.observation, now, self.box.distance_cm, self.box.distance_time))
            if error:
                raise ValueError(error)
            self.active = True
            self.confirmed = False
            self.deadline = now + 0.6
            self.search_enabled = search
            self.search_started = None
            self.phase = 'tracking'
            self.reason = 'Starting Search & Follow' if search else 'Starting tag following'

    def heartbeat(self):
        with self.lock:
            if not self.active or time.monotonic() >= self.deadline:
                self.halt('App connection lost — stopped')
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
                self.halt('App or wheel controller disconnected — stopped')
                return
            if not self.confirmed:
                motor.command('stop')
                return
            if not self.camera_ready or now - self.frame_time > 0.35:
                self.halt('Camera frames unavailable — stopped')
                return
            error = range_error(now, self.box.distance_cm, self.box.distance_time)
            if error:
                self.halt(error)
                return
            if self.search_enabled:
                fresh_tag = bool(self.observation and now - self.observation['time'] <= 0.35)
                if fresh_tag:
                    error = tracking_error(self.observation, now, self.box.distance_cm, self.box.distance_time)
                    if error:
                        self.halt(error)
                        return
                if not fresh_tag or self.match_count < 3:
                    if self.search_started is None:
                        self.search_started = now
                        self.search_direction = 'left' if self.last_x < 0 else 'right'
                    elapsed = now - self.search_started
                    if elapsed >= SEARCH_SECONDS + SEARCH_SETTLE_SECONDS:
                        self.phase = 'waiting'
                        self.reason = 'Code not found — waiting; will resume if it reappears'
                        motor.command('stop')
                    elif elapsed < SEARCH_SETTLE_SECONDS:
                        self.phase = 'searching'
                        self.reason = 'Code missing — stopping forward motion before searching'
                        motor.command('stop')
                    else:
                        self.phase = 'searching'
                        self.reason = 'Searching for the code — turning ' + self.search_direction
                        motor.command(self.search_direction, now, speed=min(motor.speed, 90))
                    return
                self.phase = 'tracking'
                self.search_started = None
            self.last_x = self.observation['x'] if self.observation else self.last_x
            direction, self.reason = steering(self.observation, self.desired, now,
                                              self.box.distance_cm, self.box.distance_time)
            # Visible-only mode retains its tested stop-on-tag-loss behavior.
            if direction == 'stop' and self.reason != 'At the selected distance':
                self.halt(self.reason)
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
                fixed_focus = self.box.config.get('camera_fixed_lens_position')
                if fixed_focus is None:
                    camera.set_controls({'AfMode': controls.AfModeEnum.Continuous})
                elif type(fixed_focus) not in (int, float) or not math.isfinite(fixed_focus) or not 0 <= fixed_focus <= 32:
                    raise ValueError('Invalid fixed camera lens position')
                else:
                    camera.set_controls({'AfMode': controls.AfModeEnum.Manual, 'LensPosition': fixed_focus})
            camera.start()
            self.camera_ready = True
            self.error = None
            while self.box.running:
                # Time before capture, so a frozen capture cannot refresh an old observation.
                captured = time.monotonic()
                publisher = getattr(self.box, 'frame_publisher', None)
                metadata = {}
                if publisher:
                    request = camera.capture_request()
                    try:
                        frame = request.make_array('main')
                        metadata = request.get_metadata()
                    finally:
                        request.release()
                else:
                    frame = camera.capture_array('main')
                if publisher:
                    lens = metadata.get('LensPosition')
                    fixed = self.box.config.get('camera_fixed_lens_position')
                    locked = fixed is not None and lens is not None and abs(lens - fixed) < .05
                    publisher.offer(frame, captured, self.box.distance_cm, self.box.distance_time,
                                    lens_position=lens, focus_locked=locked)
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
                    self.frame_time = captured
                    self.match_count = self.match_count + 1 if observation else 0
                time.sleep(0.01)
        except Exception as exc:
            self.camera_ready = False
            self.error = 'Camera tracking unavailable: ' + type(exc).__name__
        finally:
            with self.lock:
                self.observation = None
                self.camera_ready = False
                self.frame_time = 0
                self.match_count = 0
            if camera:
                camera.close()
