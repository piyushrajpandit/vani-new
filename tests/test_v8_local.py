import unittest
from unittest.mock import patch

from server.voice import v8_local


@patch.object(v8_local.http.client, 'HTTPConnection')
class FeeTests(unittest.TestCase):
    original = dict(reply='ECG costs 400 rupees.', detectedLang='en')

    def test_reject_changed_amount(self, client):
        response = client.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"reply":"The fee for ECG is 450 rupees."}'
        self.assertIs(v8_local.phrase(self.original), self.original)

    def test_timeout(self, client):
        client.return_value.request.side_effect = TimeoutError
        self.assertIs(v8_local.phrase(self.original), self.original)
        client.return_value.close.assert_called_once()

    def test_skip(self, client):
        for fields in [dict(safety=True),dict(step='otp'),dict(detectedLang='kn'),
                       dict(reply='Shall I book 11:00?'),dict(handoff=True)]:
            obj = dict(self.original, **fields)
            self.assertIs(v8_local.phrase(obj), obj)
        client.assert_not_called()

    def test_hindi(self, client):
        response = client.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = '{"reply":"MRI की फीस 5000 रुपये है।"}'.encode()
        obj = dict(reply='एमआरआई का शुल्क 5000 रुपये.', detectedLang='hi',session='private')
        self.assertEqual(v8_local.phrase(obj)['reply'],'एमआरआई की फीस 5000 रुपये है।')
        self.assertNotIn('private',client.return_value.request.call_args.args[2])
