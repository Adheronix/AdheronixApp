"""Goal-directed deterministic planner. Outputs proposals, never hardware writes."""
from dataclasses import dataclass
import math
from .safety import fresh


@dataclass(frozen=True)
class Tag:
    family: str
    identity: int
    frame: int
    timestamp: float
    x: float
    distance_m: float | None
    reprojection_px: float | None


class Mission:
    def __init__(self, memory, mission_id, bed_id):
        if not mission_id:
            raise ValueError('Unique mission identifier required')
        self.memory, self.id, self.bed_id = memory, mission_id, bed_id
        self.bed = memory.bed(bed_id)
        self.state = 'LOCALIZE'
        self.reason = 'Match a taught landmark'
        self.current = None
        self.edge = None
        self.edge_started = None
        self.verification = []
        self.last_verified = None
        self.confirmed_by = None
        self.access_authorized = False

    def stop(self, reason='Operator stop'):
        self.state, self.reason = 'STOPPED', reason
        self.access_authorized = False
        self.verification.clear()

    def step(self, now, node=None, localization_confidence=0, tag=None, blocked=False):
        proposal = dict(direction='stop', pwm=0)
        if self.state in ('STOPPED', 'COMPLETE'):
            return proposal
        correct = tag is not None and (tag.family, tag.identity) == (self.bed['family'], self.bed['tag']) and fresh(tag.timestamp, now, .35)
        if self.state == 'AWAIT_CONFIRMATION':
            # Arrival and access permission expire when the exact tag is lost.
            if not correct or not self._arrival_pose(tag):
                self.stop('Destination verification lost')
            else:
                self.last_verified = now
            return proposal
        if not node or not math.isfinite(localization_confidence) or localization_confidence < .75:
            self.state, self.reason = 'LOCALIZE', 'Localization uncertain — remain stopped'
            self.edge = None
            self.verification.clear()
            return proposal
        self.current = node
        if blocked:
            if self.edge:
                self.memory.block(self.edge['src'], self.edge['dst'])
            self.edge = None
            self.state, self.reason = 'BLOCKED', 'Obstacle — consider only validated alternate routes'
            self.verification.clear()
            return proposal
        if correct:
            self.edge = None
            if not self._valid_pose(tag):
                self.state, self.reason = 'VERIFY', 'Calibrated, unambiguous tag pose required'
                self.verification.clear()
                return proposal
            if self._arrival_pose(tag):
                self.state, self.reason = 'VERIFY', 'Verifying assigned bed across distinct frames'
                if self.verification and (tag.frame < self.verification[-1][0] or tag.timestamp < self.verification[-1][1]):
                    self.stop('Out-of-order tag evidence')
                    return proposal
                if self.verification and tag.timestamp-self.verification[-1][1] > .35:
                    self.verification.clear()
                if not self.verification or (tag.frame > self.verification[-1][0] and tag.timestamp > self.verification[-1][1]):
                    self.verification.append((tag.frame, tag.timestamp))
                if len(self.verification) >= 5 and self.verification[-1][1]-self.verification[0][1] >= 1:
                    self.state, self.reason = 'AWAIT_CONFIRMATION', 'Assigned bed verified; patient or caregiver confirmation required'
                    self.last_verified = now
                return proposal
            self.verification.clear()
            self.state, self.reason = 'APPROACH', 'Approach only the assigned marker'
            if abs(tag.x) > .15:
                return dict(direction='right' if tag.x > 0 else 'left', pwm=80)
            if tag.distance_m > .65:
                return dict(direction='forward', pwm=80)
            return proposal  # Too close: do not reverse blindly.
        self.verification.clear()
        # A semantically detected bed is a search hint, never proof of identity.
        if self.edge:
            if node == self.edge['dst']:
                self.edge = None
            elif node != self.edge['src']:
                self.stop('Unexpected landmark during taught route')
                return proposal
            elif now-self.edge_started > self.edge['seconds']:
                self.stop('Taught segment expired without destination landmark')
                return proposal
            else:
                self.state = 'REPEAT'
                return dict(direction=self.edge['action'], pwm=80)
        self.memory.inspect(self.id, node)
        target = self.memory.next_search(self.id, node, self.bed['node'])
        if target is None:
            self.state, self.reason = 'NOT_FOUND', 'All reachable taught viewpoints inspected; request help'
            return proposal
        route = self.memory.route(node, target)
        if not route:
            self.state, self.reason = 'BLOCKED', 'No validated route to next search location'
            return proposal
        self.edge, self.edge_started = route[0], now
        self.state, self.reason = 'SEARCH', 'Inspect next remembered viewpoint: '+target
        return proposal  # Stop on every transition, move only on a subsequent observation.

    @staticmethod
    def _valid_pose(tag):
        return (tag.distance_m is not None and tag.reprojection_px is not None
                and all(math.isfinite(x) for x in (tag.distance_m,tag.reprojection_px,tag.x))
                and 0 < tag.distance_m < 5 and 0 <= tag.reprojection_px <= 2 and abs(tag.x) <= 1)

    def _arrival_pose(self, tag):
        return self._valid_pose(tag) and .4 <= tag.distance_m <= .65 and abs(tag.x) <= .15

    def confirm(self, role, now, *, identity_verified=False, lock_present=False):
        if (self.state != 'AWAIT_CONFIRMATION' or self.last_verified is None
                or not fresh(self.last_verified, now, .35) or identity_verified is not True
                or role not in ('patient', 'caregiver')):
            raise ValueError('Fresh assigned-bed verification and authenticated patient/caregiver required')
        if lock_present is not True:
            raise ValueError('No verified medication lock actuator; physical access cannot be controlled')
        self.confirmed_by = role
        self.access_authorized = True
        # A lock integration must consume this permission atomically while stopped.
        return True

    def status(self):
        return dict(mission=self.id, bed=self.bed_id, state=self.state, reason=self.reason,
                    accessAuthorized=self.access_authorized)
