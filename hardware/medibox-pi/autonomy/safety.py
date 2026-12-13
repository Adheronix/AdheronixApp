"""Deterministic safety policy, independent of inference and mission planning."""
from dataclasses import dataclass
import math
import threading
import time


@dataclass(frozen=True)
class Evidence:
    camera_time: float
    range_time: float
    range_cm: float | None
    localization_time: float
    localization_confidence: float
    operator_time: float
    swept_clear_time: float = 0
    person_in_path: bool = False
    emergency: bool = False
    controller_ready: bool = False


def fresh(stamp, now, limit):
    return math.isfinite(stamp) and 0 <= now - stamp <= limit


class SafetyController:
    """Faults latch. New AI observations cannot clear a stop."""
    def __init__(self, motors_enabled=False, max_pwm=80, stop_cm=35):
        if not 0 < max_pwm <= 90 or stop_cm < 35:
            raise ValueError('Unsafe navigation limits')
        self.motors_enabled = motors_enabled
        self.max_pwm = max_pwm
        self.stop_cm = stop_cm
        self.fault = None
        self.lock = threading.RLock()

    def reset(self, *, operator_confirmed):
        with self.lock:
            if operator_confirmed is not True:
                raise ValueError('Operator acknowledgement required')
            self.fault = None

    def check(self, e, now, direction='forward', pwm=80):
        with self.lock:
            reason = None
            if e.emergency:
                reason = 'Emergency stop'
            elif not e.controller_ready:
                reason = 'Wheel controller unavailable'
            elif not fresh(e.camera_time, now, .35):
                reason = 'Camera stale'
            elif (not fresh(e.range_time, now, .35) or e.range_cm is None
                  or not math.isfinite(e.range_cm) or e.range_cm <= 0):
                reason = 'Range sensor unreliable'
            elif e.range_cm < self.stop_cm:
                reason = 'Obstacle clearance insufficient'
            elif (not fresh(e.localization_time, now, .5)
                  or not math.isfinite(e.localization_confidence)
                  or e.localization_confidence < .75):
                reason = 'Localization uncertain'
            elif not fresh(e.operator_time, now, .6):
                reason = 'Supervisor connection lost'
            elif e.person_in_path:
                reason = 'Person in path'
            elif direction not in ('forward', 'left', 'right', 'stop'):
                reason = 'Unsupported motion'
            elif not math.isfinite(pwm) or not 0 <= pwm <= self.max_pwm:
                reason = 'Speed limit exceeded'
            elif direction in ('left', 'right') and not fresh(e.swept_clear_time, now, .5):
                # The front sonar does not measure the swept sides/rear of a turn.
                reason = 'Turn clearance unverified'
            if reason:
                self.fault = self.fault or reason
            return self.fault

    def authorize(self, e, now, direction, pwm):
        reason = self.check(e, now, direction, pwm)
        if reason:
            return 'stop', 0, reason
        if not self.motors_enabled:
            return 'stop', 0, 'Observation mode: motors disabled'
        return direction, pwm, 'Permitted'


class SafetyWatchdog:
    """Separate 50 Hz watchdog. Inference must run outside this thread.

    stop() must revoke the host motion lease, not merely send a zero command.
    The Arduino's independent 400 ms watchdog remains required.
    """
    def __init__(self, policy, evidence, stop, clock=time.monotonic):
        self.policy, self.evidence, self.stop, self.clock = policy, evidence, stop, clock
        self.done = threading.Event()

    def run(self):
        try:
            while not self.done.wait(.02):
                if self.policy.check(self.evidence(), self.clock()):
                    self.stop()
        except BaseException:
            self.stop()
            raise

    def close(self):
        self.done.set()
        self.stop()
