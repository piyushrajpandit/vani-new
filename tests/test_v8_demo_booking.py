"""Run directly with the CarePlus virtual environment."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class DemoBooking(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ,VANI_STORAGE='sqlite'))
        self.enterContext(patch.object(sys,'path',[str(Path(__file__).resolve().parents[1]/'server/voice'),*sys.path]))
        import care, booking, v8_local
        db = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()/'test.sqlite'
        self.enterContext(patch.object(care,'db',db))
        self.enterContext(patch.object(v8_local,'DEMO_DB',db))
        self.enterContext(patch.object(v8_local,'pending',{}))
        self.enterContext(patch.object(v8_local,'infer',return_value=None))
        care.setup()
        booking.setup()
        self.api = v8_local
        self.care = care

    def select(self,lang='en'):
        args=dict(doctor='Sharma',lang=lang)
        offer=self.api.appointment(args)['offer']
        chosen=self.api.appointment(dict(args,offer=offer,choice=0))
        return dict(token=chosen['token'],action='confirm')

    def test_recheck(self):
        one,two=self.select(),self.select('hi')
        self.assertIn('reference',self.api.decide(one))
        self.assertTrue(self.api.decide(one)['expired'])
        self.assertNotIn('reference',self.api.decide(two))
        with self.care.connect(readonly=True) as c:
            self.assertEqual(c.select('appointments',['count(*)'],{'patient':'Vani Demo'}).fetchone()[0],1)

    def test_original_call_verification(self):
        import booking
        sid='original-local'
        self.enterContext(patch.object(self.api,'offers',{}))
        self.api.local_turn(sid,'When is Doctor Sharma available?', 'en')
        self.assertIsNone(self.api.local_turn('other','second','en'))
        self.assertNotIn('step',self.api.local_turn(sid,'yes','en'))
        self.assertEqual(self.api.local_turn(sid,'first','en')['step'],'name')
        self.assertIsNone(self.api.local_turn(sid,'When is Doctor Verma available?','en'))
        def ask(q):
            return booking.turn(sid,q,'','en')
        self.assertEqual(ask('Vani Example')['step'],'mobile')
        result=ask('9876543210')
        self.assertEqual(result['step'],'otp')
        self.assertEqual(ask(str(result['otp']))['step'],'confirm')
        self.assertTrue(ask('confirm')['booking'])

    def test_english_offered_slots(self):
        self.enterContext(patch.object(self.api,'offers',{}))
        for choice,expected in [('Book the second one','10:30'),('Please select the first slot','10:00'),
                                ("Don't book the second one",None)]:
            with self.subTest(choice=choice), patch.object(self.api,'appointment',return_value=dict(
                    reply='Choose',offer=dict(doctor='Sharma',day='2030-01-01',times=['10:00','10:30']))):
                self.api.local_turn(choice,'When is Doctor Sharma available?','en')
                with patch('booking.turn') as book:
                    self.api.local_turn(choice,choice,'en')
                    if expected:
                        self.assertTrue(book.call_args.args[1].endswith(expected))
                    else:
                        book.assert_not_called()

    def test_hindi_availability_and_times(self):
        self.enterContext(patch.object(self.api,'offers',{}))
        for i,(question,choice,expected) in enumerate([
            ('डॉक्टर शर्मा कब आएंगे?', 'मुझे दूसरा वाला बुक कर दीजिए', '10:30'),
            ('डॉ. शर्मा जी कितने बजे मिलेंगे?', 'सुबह १० बजे', '10:00'),
            ('डॉक्टर शर्मा कब अवेलेबल हैं?', 'साढ़े दस बजे वाला ठीक है', '10:30'),
        ]):
            sid='hi-'+str(i)
            with patch.object(self.api,'appointment',return_value=dict(
                    reply='समय चुनें',offer=dict(doctor='Sharma',day='2030-01-01',times=['10:00','10:30']))):
                self.assertEqual(self.api.local_turn(sid,question,'hi')['detectedLang'],'hi')
            with patch('booking.turn') as book:
                self.api.local_turn(sid,choice,'hi')
                self.assertTrue(book.call_args.args[1].endswith(expected))

    def test_discard_expire_and_database_guard(self):
        req=self.select()
        self.api.decide(dict(req,action='discard'))
        self.assertTrue(self.api.decide(req)['expired'])
        req=self.select()
        with patch.object(self.care,'db',Path('other.sqlite')):
            with self.assertRaises(ValueError):
                self.api.decide(req)
        with patch.object(self.api.time,'monotonic',return_value=float('inf')):
            self.assertTrue(self.api.decide(req)['expired'])


if __name__=='__main__':
    unittest.main()
