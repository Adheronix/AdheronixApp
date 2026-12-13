import collections
import http.client
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest import mock
from types import SimpleNamespace
from http.server import ThreadingHTTPServer
from medibox import Box, Handler, Motor
from tag_follow import TagFollower, steering
from distance_filter import DistanceFilter
from wheel_map import choose, FACING_POSITIONS


class Serial:
    in_waiting = 0
    def __init__(self): self.written = []
    def write(self, value): self.written.append(value)


def motor():
    m = Motor.__new__(Motor)
    m.lock = threading.RLock()
    m.serial = Serial()
    m.speed = 90
    m.drive_speed = 90
    m.max_speed = 140
    m.direction = 'stop'
    m.deadline = 0
    m.armed = False
    m.ready = True
    m.error = None
    m.last_ack = None
    return m


def box():
    b = Box.__new__(Box)
    b.motor = motor()
    b.lock = threading.RLock()
    b.pin = '123456'
    b.session = None
    b.failures = {}
    b.motion_token = None
    b.distance_cm = None
    b.distance_time = 0
    b.distance_raw_cm = None
    b.distance_raw_time = 0
    b.raw = 1000
    b.samples = collections.deque([1000] * 9)
    b.sensor_error = None
    b.sensor_time = time.monotonic()
    b.config = {'device_id': 'TEST-BOX', 'api_key': 'private-cloud-key', 'wheel_map_verified': True}
    b.follower = TagFollower(b)
    b.weight = None
    b.cloud = 'Not configured'
    b.last_uploaded = None
    b.lcd_status = 'Not enabled'
    b.events = []
    b.schedule = {}
    return b


class SafetyTests(unittest.TestCase):
    def test_observation_mode_blocks_all_actuation_and_revokes_existing_arm(self):
        for action,data in [('arm',{}),('move',{'direction':'forward'}),('follow-start',{})]:
            b = box()
            b.motor.armed = True
            b.config['autonomy_observation'] = True
            with self.assertRaisesRegex(ValueError, 'all driving is disabled'):
                b.action(action,data)
            self.assertFalse(b.motor.armed)
            self.assertEqual(b.motor.serial.written[-1],b'STOP\n')

    def test_cannot_move_before_arm(self):
        with self.assertRaises(ValueError): motor().command('forward', 1)

    def test_missing_heartbeat_stops(self):
        m = motor()
        m.armed = True
        m.command('forward', 1)
        m.tick(1.2)
        self.assertEqual(m.serial.written[-1], b'DRIVE 90 90\n')
        m.tick(1.56)
        self.assertEqual(m.direction, 'stop')
        self.assertEqual(m.serial.written[-1], b'STOP\n')
        self.assertFalse(m.armed)

    def test_emergency_stop_disarms(self):
        m = motor()
        m.armed = True
        m.command('left')
        m.stop()
        self.assertFalse(m.armed)
        with self.assertRaises(ValueError): m.command('forward')

    def test_bad_direction_rejected(self):
        m = motor()
        m.armed = True
        with self.assertRaises(ValueError): m.command('forward\nMOVE right 255')

    def test_obstacle_blocks_forward(self):
        b = box()
        b.motor.armed = True
        b.motion_token = 'test-motion'
        b.distance_cm = 10
        with self.assertRaisesRegex(ValueError, 'Obstacle'): b.action('move', {'direction': 'forward', 'motionToken': 'test-motion'})
        b.action('move', {'direction': 'backward', 'motionToken': 'test-motion'})

    def test_stop_revokes_delayed_motion_even_after_new_arm(self):
        b = box()
        old = b.action('arm', {})['motionToken']
        b.action('stop', {})
        new = b.action('arm', {})['motionToken']
        self.assertNotEqual(new, old)
        with self.assertRaises(ValueError): b.action('move', {'direction': 'forward', 'motionToken': old})
        self.assertEqual(b.motor.direction, 'stop')
        b.action('move', {'direction': 'right', 'motionToken': new})
        self.assertEqual(b.motor.direction, 'right')

    def test_serial_identity_requires_correct_driver_and_ready_shield(self):
        for replies, expected in [
            ([b'MEDIBOX_MOTOR_I2C_V1', b'SHIELD READY STATE 0 0'], True),
            ([b'MEDIBOX_MOTOR_V1', b'STATE 0 0'], False),
            ([b'MEDIBOX_I2C_WHEEL_BENCH_V1', b'SHIELD READY'], False),
            ([b'MEDIBOX_MOTOR_I2C_V1', b'SHIELD MISSING STATE 0 0'], False),
        ]:
            with self.subTest(replies=replies):
                link = Serial()
                link.reset_input_buffer = lambda: None
                queue = iter(replies)
                link.readline = lambda: next(queue, b'')
                with mock.patch.dict('sys.modules', serial=SimpleNamespace(Serial=lambda *a, **k: link)), \
                     mock.patch('medibox.time.sleep'), mock.patch('medibox.time.monotonic', side_effect=[100, 100, 100.1, 100.2, 103]):
                    m = Motor('/test', max_speed=255)
                self.assertEqual(m.ready, expected)
                self.assertEqual(m.max_speed, 160)
                self.assertFalse(m.armed)
                self.assertFalse(any(b'DRIVE' in command for command in link.written))

    def test_speed_limit_cannot_be_raised_from_phone(self):
        b = box()
        with self.assertRaises(ValueError): b.action('speed', {'speed': 255})

    def test_stale_sensor_cannot_tare(self):
        b = box()
        b.sensor_time = 0
        with self.assertRaises(ValueError): b.action('tare', {})

    def test_calibrate_requires_tare_and_valid_mass(self):
        b = box()
        with self.assertRaises(ValueError): b.action('calibrate', {'grams': 100})
        b.config['tare_raw'] = 0
        for grams in [0, -1, float('nan'), float('inf'), 99999]:
            with self.assertRaises(ValueError): b.action('calibrate', {'grams': grams})

    def test_calibration_persists_real_signed_factor(self):
        b = box()
        with tempfile.TemporaryDirectory() as directory:
            b.config_path = Path(directory) / 'config.json'
            b.action('tare', {})
            b.raw = -12100
            b.action('calibrate', {'grams': 100})
            self.assertEqual(json.loads(b.config_path.read_text())['counts_per_gram'], -131)
            self.assertEqual(b.config_path.stat().st_mode & 0o777, 0o600)


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.server.box = box()
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def request(self, path, data, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port)
        connection.request('POST', path, json.dumps(data), {'Content-Type': 'application/json', **(headers or {})})
        response = connection.getresponse()
        body = json.loads(response.read())
        result = (response.status, body, response.getheader('Set-Cookie'))
        connection.close()
        return result

    def test_anonymous_motion_rejected(self):
        self.assertEqual(self.request('/api/arm', {})[0], 401)

    def test_cross_origin_motion_rejected(self):
        self.assertEqual(self.request('/api/arm', {}, {'Origin': 'http://evil.example'})[0], 403)

    def test_pairing_arm_move_stop_and_old_session_revocation(self):
        status, _, cookie = self.request('/api/pair', {'code': '123456'})
        self.assertEqual(status, 200)
        headers = {'Cookie': cookie.split(';')[0]}
        self.assertEqual(self.request('/api/move', {'direction': 'forward'}, headers)[0], 400)
        status, armed, _ = self.request('/api/arm', {}, headers)
        self.assertEqual(status, 200)
        self.assertEqual(self.request('/api/move', {'direction': 'forward', 'motionToken': armed['motionToken']}, headers)[0], 200)
        self.assertEqual(self.server.box.motor.direction, 'forward')
        self.request('/api/pair', {'code': '123456'})
        self.assertFalse(self.server.box.motor.armed)
        self.assertEqual(self.request('/api/arm', {}, headers)[0], 401)

    def test_pairing_guess_limit(self):
        for _ in range(5): self.assertEqual(self.request('/api/pair', {'code': 'bad'})[0], 401)
        self.assertEqual(self.request('/api/pair', {'code': '123456'})[0], 429)

    def test_mobile_pairing_bearer_and_revocation(self):
        status, paired, _ = self.request('/api/pair', {'code': '123456', 'client': 'mobile'})
        self.assertEqual(status, 200)
        self.assertEqual(paired['deviceId'], 'TEST-BOX')
        headers = {'Authorization': 'Bearer ' + paired['token']}
        self.assertEqual(self.request('/api/arm', {}, headers)[0], 200)
        self.server.box.follower.desired = 0.14
        self.request('/api/pair', {'code': '123456', 'client': 'mobile'})
        self.assertIsNone(self.server.box.follower.desired)
        self.assertEqual(self.request('/api/arm', {}, headers)[0], 401)
        self.assertFalse(self.server.box.motor.armed)

    def test_discovery_is_public_but_has_no_patient_data_or_secrets(self):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port)
        connection.request('GET', '/api/discovery')
        response = connection.getresponse()
        payload = response.read().decode()
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(payload)['protocol'], 'adheronix.medibox.local')
        self.assertNotIn('private-cloud-key', payload)
        self.assertNotIn('123456', payload)
        self.assertNotIn('weight', payload)
        self.assertTrue(json.loads(payload)['capabilities']['follow'])
        connection.close()

    def test_pc_tag_page_is_public_and_contains_only_the_marker(self):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port)
        with mock.patch.object(self.server.box.follower, 'target', return_value={'cells': [[1] * 6 for _ in range(6)]}):
            connection.request('GET', '/tag')
            response = connection.getresponse()
            payload = response.read().decode()
        self.assertEqual(response.status, 200)
        self.assertEqual(payload.count('class="cell black"'), 36)
        self.assertIn('tracking code 23', payload)
        self.assertNotIn('private-cloud-key', payload)
        self.assertNotIn('123456', payload)
        connection.close()


class WheelPromptTests(unittest.TestCase):
    def test_facing_operator_viewpoint(self):
        self.assertEqual(FACING_POSITIONS, {'1': 'FR', '2': 'RR', '3': 'FL', '4': 'RL'})

    def test_blank_repeats_and_invalid_direction_reprompts(self):
        repeat = mock.Mock()
        with mock.patch('builtins.input', side_effect=['', 'wrong', 't']), mock.patch('builtins.print'):
            self.assertEqual(choose('Direction?', ('T', 'A'), repeat), 'T')
        repeat.assert_called_once()


class DistanceFilterTests(unittest.TestCase):
    def stable_filter(self):
        f = DistanceFilter()
        for i in range(5): f.update(50, i * 0.06)
        return f

    def test_far_spikes_are_smoothed_after_warmup(self):
        f = DistanceFilter()
        self.assertEqual(f.update(50, 0), (None, 0))
        self.assertEqual(f.update(49, 0.06), (None, 0))
        self.assertEqual(f.update(51, 0.12)[0], 50)
        self.assertEqual(f.update(200, 0.18)[0], 50.5)
        self.assertEqual(f.update(50, 0.24)[0], 50)

    def test_single_close_obstacle_is_immediate_and_not_averaged_away(self):
        f = self.stable_filter()
        self.assertEqual(f.update(15, 0.30)[0], 15)
        self.assertEqual(f.update(80, 0.36)[0], 15)
        self.assertEqual(steering({'x': 0, 'size': 0.1, 'time': 0.30}, 0.14, 0.30, 15, 0.30)[0], 'stop')

    def test_near_reading_bypasses_warmup_without_rounding_through_stop_limit(self):
        f = DistanceFilter()
        value, stamp = f.update(34.99, 1)
        self.assertEqual(value, 34.99)
        self.assertEqual(steering({'x': 0, 'size': 0.1, 'time': 1}, 0.14, 1, value, stamp)[0], 'stop')

    def test_dropouts_do_not_refresh_valid_time_and_expire(self):
        f = self.stable_filter()
        self.assertEqual(f.update(None, 0.4), (50, 0.24))
        self.assertEqual(f.update(None, 0.6), (None, 0))

    def test_invalid_values_never_refresh_sensor_freshness(self):
        f = self.stable_filter()
        for value in (float('nan'), float('inf'), -1, 0, 201):
            self.assertEqual(f.update(value, 0.4), (50, 0.24))
        self.assertEqual(f.update(None, 1), (None, 0))

    def test_old_samples_do_not_bias_reacquisition(self):
        f = self.stable_filter()
        self.assertEqual(f.update(100, 2), (None, 0))
        self.assertEqual(f.update(101, 2.06), (None, 0))
        self.assertEqual(f.update(99, 2.12)[0], 100)

    def test_sustained_farther_target_is_eventually_adopted(self):
        f = self.stable_filter()
        for i in range(5): value, _ = f.update(80, 0.3 + i * 0.06)
        self.assertEqual(value, 80)

    def test_stale_range_is_hidden_in_state_and_cannot_enable_follow(self):
        b = box()
        b.follower.camera_ready = True
        b.distance_cm = 50
        b.distance_raw_cm = 50
        b.distance_time = b.distance_raw_time = time.monotonic() - 0.36
        state = b.state()
        self.assertIsNone(state['distanceCm'])
        self.assertIsNone(state['distanceRawCm'])
        self.assertFalse(state['follow']['available'])


class FollowTests(unittest.TestCase):
    def test_camera_applies_mount_rotation_before_tracking(self):
        for rotation in (0, 180, 90):
            with self.subTest(rotation=rotation):
                b = box()
                b.running = True
                b.config['camera_rotation'] = rotation
                camera = mock.Mock()
                camera.camera_controls = {}
                def capture(_):
                    b.running = False
                    return SimpleNamespace(shape=(720, 1280, 3))
                camera.capture_array.side_effect = capture
                fake_cv = SimpleNamespace(COLOR_BGR2GRAY=6, cvtColor=lambda frame, _: frame,
                    aruco=SimpleNamespace(DICT_4X4_50=0, getPredefinedDictionary=lambda _: object(),
                        ArucoDetector=lambda _: SimpleNamespace(detectMarkers=lambda frame: ([], None, []))))
                modules = {'cv2': fake_cv, 'picamera2': SimpleNamespace(Picamera2=lambda: camera),
                    'libcamera': SimpleNamespace(Transform=lambda **kwargs: kwargs)}
                with mock.patch.dict('sys.modules', modules), mock.patch('tag_follow.time.sleep'):
                    b.follower.camera_loop()
                if rotation == 90:
                    camera.create_video_configuration.assert_not_called()
                    self.assertIn('ValueError', b.follower.error)
                else:
                    options = camera.create_video_configuration.call_args.kwargs
                    self.assertEqual(options['transform'], {'hflip': rotation == 180, 'vflip': rotation == 180})
                    camera.start.assert_called_once()
                    camera.close.assert_called_once()
                self.assertFalse(b.motor.armed)
                self.assertEqual(b.motor.serial.written, [])

    def test_lost_stale_out_of_range_obstacle_and_sensor_failure_stop(self):
        good = {'x': 0, 'size': 0.1, 'time': 10}
        for obs, distance, stamp in [(None, 100, 10), ({**good, 'time': 9}, 100, 10),
                ({**good, 'size': 0.01}, 100, 10), ({**good, 'size': 0.7}, 100, 10),
                (good, 25, 10), (good, None, 10), (good, 100, 9), (good, float('nan'), 10)]:
            self.assertEqual(steering(obs, 0.14, 10, distance, stamp)[0], 'stop')

    def test_relative_size_and_bearing(self):
        observation = {'x': 0, 'size': 0.1, 'time': 10}
        self.assertEqual(steering(observation, 0.14, 10, 100, 10)[0], 'forward')
        self.assertEqual(steering({**observation, 'x': -0.4}, 0.14, 10, 100, 10)[0], 'left')
        self.assertEqual(steering({**observation, 'x': 0.4}, 0.14, 10, 100, 10)[0], 'right')
        self.assertEqual(steering(observation, 0.1, 10, 100, 10)[0], 'stop')

    def ready_box(self):
        b = box()
        b.follower.camera_ready = True
        b.follower.frame_time = time.monotonic()
        b.follower.match_count = 3
        b.follower.observation = {'x': 0, 'size': 0.14, 'time': time.monotonic()}
        b.distance_cm = 100
        b.distance_time = time.monotonic()
        return b

    def test_no_motion_before_confirmation_and_missing_heartbeat_disarms(self):
        b = self.ready_box()
        result = b.action('follow-start', {})
        b.follower.observation['size'] = 0.1
        b.follower.tick()
        self.assertEqual(b.motor.direction, 'stop')
        b.action('follow-heartbeat', result)
        b.follower.tick()
        self.assertEqual(b.motor.direction, 'forward')
        b.follower.deadline = 0
        b.follower.tick()
        self.assertFalse(b.follower.active)
        self.assertFalse(b.motor.armed)

    def test_off_centre_start_aligns_before_advancing(self):
        b = self.ready_box()
        b.follower.observation['x'] = 0.65
        result = b.action('follow-start', {})
        b.follower.tick()
        self.assertEqual(b.motor.direction, 'stop')
        b.action('follow-heartbeat', result)
        b.follower.tick()
        self.assertEqual(b.motor.direction, 'right')
        b.follower.observation['x'] = 0
        b.follower.tick()
        self.assertEqual(b.motor.direction, 'stop')
        b.follower.observation['size'] = 0.1
        b.follower.tick()
        self.assertEqual(b.motor.direction, 'forward')

    def test_off_centre_alignment_never_overrides_obstacle_stop(self):
        observation = {'x': -0.7, 'size': 0.14, 'time': 10}
        self.assertEqual(steering(observation, 0.14, 10, 20, 10)[0], 'stop')
        self.assertEqual(steering(observation, 0.14, 10, None, 10)[0], 'stop')

    def test_stop_revokes_follow_and_late_heartbeat(self):
        b = self.ready_box()
        result = b.action('follow-start', {})
        b.action('stop', {})
        with self.assertRaises(ValueError): b.action('follow-heartbeat', result)
        self.assertFalse(b.follower.active)
        self.assertFalse(b.motor.armed)

    def test_lost_tag_disarms_without_searching_blindly(self):
        b = self.ready_box()
        result = b.action('follow-start', {})
        b.action('follow-heartbeat', result)
        b.follower.observation = None
        b.follower.tick()
        self.assertFalse(b.follower.active)
        self.assertFalse(b.motor.armed)
        self.assertEqual(b.motor.direction, 'stop')

    def test_unverified_wheels_block_manual_and_follow(self):
        b = self.ready_box()
        b.config['wheel_map_verified'] = False
        for action in ('arm', 'follow-start'):
            with self.assertRaisesRegex(ValueError, 'wheel'): b.action(action, {})

    def test_follow_readiness_requires_fresh_clear_obstacle_reading(self):
        b = self.ready_box()
        self.assertTrue(b.follower.state()['available'])
        for distance, stamp in [(None, time.monotonic()), (20, time.monotonic()), (100, 0)]:
            b.distance_cm, b.distance_time = distance, stamp
            self.assertFalse(b.follower.state()['available'])

    def test_wall_reference_survives_stop_and_start_from_farther_back(self):
        b = self.ready_box()
        b.action('follow-reference', {})
        self.assertEqual(b.follower.desired, 0.14)
        self.assertFalse(b.motor.armed)
        b.follower.observation['size'] = 0.04
        result = b.action('follow-start', {})
        self.assertEqual(b.follower.desired, 0.14)
        b.action('follow-heartbeat', result)
        b.follower.tick()
        self.assertEqual(b.motor.direction, 'forward')
        b.action('stop', {})
        b.distance_time = 0
        with self.assertRaisesRegex(ValueError, 'sensor'): b.action('follow-start', {})

    def test_reference_rejects_missing_or_invalid_tag_without_moving(self):
        b = self.ready_box()
        b.follower.observation = None
        with self.assertRaises(ValueError): b.action('follow-reference', {})
        self.assertFalse(b.motor.armed)
        self.assertIsNone(b.follower.desired)


class SearchTests(unittest.TestCase):
    def ready(self, reference=True):
        b = box()
        b.config['supervised_search_bench'] = True
        b.follower.camera_ready = True
        b.follower.frame_time = 100
        b.follower.desired = 0.14 if reference else None
        b.distance_cm = 100
        b.distance_time = 100
        return b

    def test_free_turn_search_is_disabled_in_production_by_default(self):
        b = self.ready()
        b.config.pop('supervised_search_bench')
        with self.assertRaisesRegex(ValueError, 'lifted-wheel'):
            self.start(b)
        self.assertFalse(b.motor.armed)

    def start(self, b):
        with mock.patch('tag_follow.time.monotonic', return_value=100):
            result = b.action('follow-start', {'search': True})
            b.action('follow-heartbeat', result)
        return result

    def tick(self, b, now, observation=None, matches=0, distance=100, camera=True):
        b.follower.frame_time = now if camera else now - 1
        b.distance_cm, b.distance_time = distance, now
        b.follower.deadline = now + 0.6
        b.follower.observation = None if observation is None else {**observation, 'time': now}
        b.follower.match_count = matches
        with mock.patch('tag_follow.time.monotonic', return_value=now):
            b.follower.tick()

    def test_search_requires_a_saved_gap_if_code_is_not_visible(self):
        b = self.ready(reference=False)
        with mock.patch('tag_follow.time.monotonic', return_value=100):
            with self.assertRaisesRegex(ValueError, 'stopping distance'):
                b.action('follow-start', {'search': True})
        self.assertFalse(b.motor.armed)

    def test_search_cannot_move_until_client_confirms_start(self):
        b = self.ready()
        with mock.patch('tag_follow.time.monotonic', return_value=100):
            b.action('follow-start', {'search': True})
        self.tick(b, 100.4)
        self.assertEqual(b.motor.direction, 'stop')
        self.assertFalse(b.follower.confirmed)

    def test_search_only_turns_and_caps_power(self):
        b = self.ready()
        b.motor.speed = 140
        self.start(b)
        self.tick(b, 100.1)
        self.assertEqual(b.motor.direction, 'stop')
        self.tick(b, 100.5)
        self.assertEqual(b.motor.direction, 'right')
        self.assertEqual(b.motor.drive_speed, 90)
        self.assertEqual(b.follower.phase, 'searching')

    def test_search_times_out_to_stationary_waiting_and_does_not_rescan_forever(self):
        b = self.ready()
        self.start(b)
        self.tick(b, 100.1)
        self.tick(b, 109)
        self.assertEqual(b.follower.phase, 'waiting')
        self.assertEqual(b.motor.direction, 'stop')
        self.assertTrue(b.follower.active)
        self.tick(b, 150)
        self.assertEqual(b.motor.direction, 'stop')
        self.assertEqual(b.follower.phase, 'waiting')

    def test_waiting_reacquires_only_after_three_real_frame_matches(self):
        b = self.ready()
        self.start(b)
        self.tick(b, 100.1)
        self.tick(b, 109)
        observation = {'x': 0, 'size': 0.08}
        self.tick(b, 109.1, observation, matches=2)
        self.assertEqual(b.motor.direction, 'stop')
        self.tick(b, 109.2, observation, matches=3)
        self.assertEqual(b.follower.phase, 'tracking')
        self.assertEqual(b.motor.direction, 'forward')

    def test_lost_code_stops_forward_then_searches_and_can_follow_again(self):
        b = self.ready()
        self.start(b)
        self.tick(b, 100.1, {'x': 0, 'size': 0.08}, matches=3)
        self.assertEqual(b.motor.direction, 'forward')
        self.tick(b, 100.2)
        self.assertEqual(b.motor.direction, 'stop')
        self.tick(b, 100.6)
        self.assertIn(b.motor.direction, ('left', 'right'))
        self.tick(b, 100.7, {'x': 0, 'size': 0.08}, matches=3)
        self.assertEqual(b.motor.direction, 'forward')

    def test_search_starts_toward_the_last_seen_side(self):
        b = self.ready()
        b.follower.last_x = -0.5
        self.start(b)
        self.tick(b, 100.1)
        self.tick(b, 100.5)
        self.assertEqual(b.motor.direction, 'left')

    def test_obstacle_or_missing_sensor_disarms_search_and_never_auto_restarts(self):
        for distance in (20, None):
            b = self.ready()
            self.start(b)
            self.tick(b, 100.1, distance=distance)
            self.assertFalse(b.motor.armed)
            self.assertFalse(b.follower.active)
            self.tick(b, 100.2, {'x': 0, 'size': 0.08}, matches=3)
            self.assertEqual(b.motor.direction, 'stop')

    def test_stale_camera_cannot_be_treated_as_a_missing_tag_to_search(self):
        b = self.ready()
        self.start(b)
        self.tick(b, 100.1, camera=False)
        self.assertFalse(b.motor.armed)
        self.assertFalse(b.follower.active)

    def test_expired_heartbeat_stops_immediately_without_waiting_for_motor_lease(self):
        b = self.ready()
        result = self.start(b)
        b.motor.command('forward', 100)
        with mock.patch('tag_follow.time.monotonic', return_value=100.7):
            with self.assertRaises(ValueError): b.action('follow-heartbeat', result)
        self.assertFalse(b.motor.armed)
        self.assertEqual(b.motor.direction, 'stop')
        self.assertEqual(b.motor.serial.written[-1], b'STOP\n')

    def test_stop_revokes_search_and_future_tag_reappearance(self):
        b = self.ready()
        result = self.start(b)
        b.action('stop', {})
        self.tick(b, 100.2, {'x': 0, 'size': 0.08}, matches=3)
        self.assertEqual(b.motor.direction, 'stop')
        with self.assertRaises(ValueError): b.action('follow-heartbeat', result)

    def test_invalid_search_mode_is_rejected(self):
        b = self.ready()
        with mock.patch('tag_follow.time.monotonic', return_value=100):
            with self.assertRaises(ValueError): b.action('follow-start', {'search': 'yes'})
        self.assertFalse(b.motor.armed)


if __name__ == '__main__': unittest.main()
