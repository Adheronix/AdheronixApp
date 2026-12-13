"""Short, conservative filtering of real ultrasonic echoes."""
from collections import deque
import math
import statistics
import time

DISTANCE_STALE_SECONDS = 0.35
FOLLOW_STOP_CM = 35


class DistanceFilter:
    def __init__(self):
        self.samples = deque(maxlen=5)
        self.last_valid = None
        self.value = None

    def update(self, distance, now=None):
        now = time.monotonic() if now is None else now
        while self.samples and now - self.samples[0][0] > 0.4:
            self.samples.popleft()
        if type(distance) in (int, float) and math.isfinite(distance) and 0 < distance <= 200:
            self.samples.append((now, distance))
            self.last_valid = now
            values = [value for _, value in self.samples]
            near = [value for value in values if value < FOLLOW_STOP_CM]
            # A median must never hide even one newly detected close obstacle.
            if near:
                self.value = min(statistics.median(values), min(near))
            else:
                self.value = statistics.median(values) if len(values) >= 3 else None
        # Failed echoes do not add samples or refresh measurement freshness.
        if self.value is None or self.last_valid is None or now - self.last_valid > DISTANCE_STALE_SECONDS:
            return None, 0
        return self.value, self.last_valid
