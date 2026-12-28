import unittest
from datetime import datetime, timedelta
from dataclasses import replace

from ai.hospital import IST, lookup, prepare, respond
from server.db.config import HospitalConfig
from server.db.repository import HospitalRepository


class GroundingTests(unittest.TestCase):
    def setUp(self):
        self.db = HospitalRepository(HospitalConfig(db_path=':memory:'))
        self.addCleanup(self.db.close)
        self.db.get_or_create_session('test')

    def test_fees(self):
        self.assertEqual(lookup(self.db, 'test', 'service', 'ECG'), 400)
        self.assertEqual(lookup(self.db, 'test', 'consultation', 'Dr. Sharma'), 800)
        self.assertIsNone(lookup(self.db, 'test', 'consultation', 'Dr. %'))
        self.db.get_or_create_session('other', hospital_id='hosp_north')
        self.assertIsNone(lookup(self.db, 'other', 'consultation', 'Dr. Sharma'))

    def test_slots(self):
        today = datetime.now(IST).date()
        friday = today + timedelta(days=(4-today.weekday()) % 7 or 7)
        self.assertEqual(lookup(self.db, 'test', 'slots', 'Dr. Sharma', friday),
                         ['10:00', '16:00'])
        self.assertIsNone(lookup(self.db, 'test', 'slots', 'Dr. Sharma', today))

    def test_beds(self):
        self.assertEqual(lookup(self.db, 'test', 'beds', 'General'), 1)
        self.db.config = replace(self.db.config, bed_stale_threshold_seconds=-1)
        self.assertIsNone(lookup(self.db, 'test', 'beds', 'General'))

    def test_fallback(self):
        args = self.db, 'test', 'Hindi', 'फीस?', 'service', 'ECG'
        self.assertEqual(respond(lambda _: 'Booked for 500', *args), 'ECG की फीस 400 रुपये है।')
        self.db.set_outage('db', True)
        self.assertIn('पुष्टि', respond(self.fail, *args))
        self.assertIn('Unverified', prepare(*args)[0])
