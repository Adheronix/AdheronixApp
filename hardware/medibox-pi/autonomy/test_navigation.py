from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import unittest
from .map_store import MapStore
from .mission import Mission, Tag
from .safety import Evidence, SafetyController


class SafetyTests(unittest.TestCase):
    def setUp(self):
        self.e=Evidence(100,100,70,100,.9,100,controller_ready=True)
        self.s=SafetyController(motors_enabled=True)

    def test_obstacle_latches_until_operator_reset(self):
        self.assertEqual(self.s.authorize(replace(self.e,range_cm=20),100,'forward',80)[0],'stop')
        self.assertEqual(self.s.authorize(self.e,100,'forward',80)[0],'stop')
        self.s.reset(operator_confirmed=True)
        self.assertEqual(self.s.authorize(self.e,100,'forward',80)[0],'forward')

    def test_stale_missing_nan_and_future_data_stop(self):
        for change in [dict(camera_time=99),dict(camera_time=101),dict(range_cm=None),
                       dict(range_cm=float('nan')),dict(range_time=99),dict(localization_confidence=float('nan')),
                       dict(localization_time=99),dict(operator_time=99),dict(person_in_path=True),dict(emergency=True)]:
            with self.subTest(change=change):
                s=SafetyController(motors_enabled=True)
                self.assertEqual(s.authorize(replace(self.e,**change),100,'forward',80)[0],'stop')

    def test_front_sonar_does_not_prove_turn_clearance(self):
        self.assertEqual(self.s.authorize(self.e,100,'left',80)[0],'stop')

    def test_default_runtime_cannot_actuate(self):
        self.assertEqual(SafetyController().authorize(self.e,100,'forward',80)[0],'stop')

    def test_speed_and_unknown_reverse_rejected(self):
        for direction,pwm in [('backward',80),('forward',100),('forward',float('nan'))]:
            self.assertEqual(SafetyController(True).authorize(self.e,100,direction,pwm)[0],'stop')


class MissionTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory()
        self.m=MapStore(Path(self.directory.name)/'map.sqlite')
        for node in ['home','hall','bed','alternate']:
            self.m.teach_node(node,node+'.png')
        for src,dst,seconds in [('home','hall',1),('hall','bed',1),('home','alternate',2),('alternate','bed',2)]:
            self.m.teach_edge(src,dst,seconds,'forward',validated=True)
        self.m.assign_bed('B1','bed','DICT_4X4_50',23,.1)
        self.mission=Mission(self.m,'mission-1','B1')

    def tearDown(self):
        self.m.close()
        self.directory.cleanup()

    def tag(self, frame, stamp, identity=23, distance=.5):
        return Tag('DICT_4X4_50',identity,frame,stamp,0,distance,.4)

    def verify(self):
        for i in range(6):
            self.mission.step(100+i*.25,'bed',.9,self.tag(i,100+i*.25))

    def test_target_hidden_selects_known_bed_route(self):
        self.assertEqual(self.mission.step(100,'home',.9)['direction'],'stop')
        self.assertEqual(self.mission.edge['dst'],'hall')
        self.assertEqual(self.mission.step(100.1,'home',.9)['direction'],'forward')

    def test_wrong_bed_cannot_verify_or_authorize(self):
        for i in range(6):
            self.mission.step(100+i*.25,'bed',.9,self.tag(i,100+i*.25,identity=24))
        self.assertNotEqual(self.mission.state,'AWAIT_CONFIRMATION')
        with self.assertRaises(ValueError):
            self.mission.confirm('patient',101,identity_verified=True,lock_present=True)

    def test_distinct_frames_and_continuous_pose_required(self):
        for i in range(8):
            self.mission.step(100+i*.25,'bed',.9,self.tag(1,100+i*.25))
        self.assertNotEqual(self.mission.state,'AWAIT_CONFIRMATION')

    def test_arrival_requires_confirmation_and_real_lock(self):
        self.verify()
        self.assertEqual(self.mission.state,'AWAIT_CONFIRMATION')
        self.assertFalse(self.mission.access_authorized)
        for args in [dict(identity_verified=False,lock_present=True),dict(identity_verified=True,lock_present=False)]:
            with self.assertRaises(ValueError): self.mission.confirm('patient',101.25,**args)
        self.assertTrue(self.mission.confirm('caregiver',101.25,identity_verified=True,lock_present=True))

    def test_tag_loss_revokes_arrival_and_access(self):
        self.verify()
        self.mission.step(101.5,'bed',.9,None)
        self.assertEqual(self.mission.state,'STOPPED')
        self.assertFalse(self.mission.access_authorized)

    def test_no_calibration_cannot_verify(self):
        for i in range(6):
            self.mission.step(100+i*.25,'bed',.9,replace(self.tag(i,100+i*.25),distance_m=None))
        self.assertEqual(self.mission.state,'VERIFY')

    def test_blocked_edge_uses_taught_alternative(self):
        self.mission.step(100,'home',.9)
        self.mission.step(100.1,'home',.9,blocked=True)
        self.mission.step(100.2,'home',.9)
        self.assertEqual(self.mission.edge['dst'],'alternate')

    def test_localization_loss_stops_proposal(self):
        self.mission.step(100,'home',.9)
        self.assertEqual(self.mission.step(100.1,None,0)['direction'],'stop')
        self.assertEqual(self.mission.state,'LOCALIZE')

    def test_expired_repeat_does_not_dead_reckon(self):
        self.mission.step(100,'home',.9)
        self.assertEqual(self.mission.step(102,'home',.9)['direction'],'stop')
        self.assertEqual(self.mission.state,'STOPPED')

    def test_inspections_remembered_and_search_terminates(self):
        for node in self.m.landmarks(): self.m.inspect('mission-1',node)
        self.mission.step(100,'bed',.9)
        self.assertEqual(self.mission.state,'NOT_FOUND')

    def test_untaught_edges_excluded(self):
        self.m.teach_node('unknown','unknown.png')
        self.m.teach_edge('home','unknown',.1,'forward')
        self.assertIsNone(self.m.route('home','unknown'))

    def test_duplicate_bed_marker_rejected_without_deleting_first(self):
        with self.assertRaises(sqlite3.IntegrityError): self.m.assign_bed('B2','hall','DICT_4X4_50',23,.1)
        self.assertEqual(self.m.bed('B1')['tag'],23)


if __name__=='__main__':
    unittest.main()
