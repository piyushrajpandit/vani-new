"""Exercise the optional running demo with python tests/test_v8_appointments.py."""
import json
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError


def query(**data):
    req = Request('http://127.0.0.1:8789/api/v8/availability',
                  json.dumps(data).encode(), {'Content-Type':'application/json'})
    with urlopen(req, timeout=15) as response:
        return json.load(response)


@unittest.skipUnless(__name__ == '__main__', 'Run directly against the local demo')
class AppointmentDemo(unittest.TestCase):
    def test_choices(self):
        for lang, doctor in [('en','Sharma'),('hi','Verma')]:
            params = dict(lang=lang, doctor=doctor)
            reply = query(**params)
            offer = reply['offer']
            for i, t in enumerate(offer['times']):
                self.assertIn(t, reply['reply'])
                chosen = query(**params, offer=offer, choice=i)
                self.assertIn(t, chosen['reply'])
                self.assertIn('No appointment' if lang=='en' else 'कोई बुकिंग नहीं', chosen['reply'])
            stale = query(**params, offer=dict(offer,day='2000-01-01'), choice=0)
            self.assertNotIn('offer', stale)
            with self.assertRaises(HTTPError) as error:
                query(**params, offer=offer, choice=-1)
            self.assertEqual(error.exception.code,400)


if __name__ == '__main__':
    unittest.main()
