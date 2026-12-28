"""Local fee and appointment wording service. Run from the repository root."""
import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import torch
from peft import PeftModel
from benchmark import load_model
from grounded import example

busy = threading.Lock()


@torch.inference_mode()
def generate(prompt):
    ids = tok.apply_chat_template([dict(role='user', content=prompt)],
                                  add_generation_prompt=True, return_tensors='pt').cuda()
    out = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids),
                         max_new_tokens=40, do_sample=False, pad_token_id=tok.eos_token_id)
    return tok.decode(out[0, ids.shape[1]:], skip_special_tokens=True).strip()


class Handler(BaseHTTPRequestHandler):
    def send_json(self, code, data):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != '/health':
            return self.send_error(404)
        self.send_json(200, dict(model='vani-v8', busy=busy.locked()))

    def do_POST(self):
        if self.path not in ('/fee','/slots') or self.headers.get('Origin') or self.headers.get('Content-Type') != 'application/json':
            return self.send_error(400)
        try:
            self.connection.settimeout(10)
            length = int(self.headers['Content-Length'])
            if not 0 < length <= 512:
                raise ValueError
            data = json.loads(self.rfile.read(length))
            lang = {'en':'English','hi':'Hindi'}[data['lang']]
            name = data['name']
            if not re.fullmatch(r'[A-Za-z][A-Za-z. -]{0,49}', name):
                raise ValueError
            if self.path == '/slots':
                kind, fee = 'slots', data['times']
                if not isinstance(fee,list) or not 1 <= len(fee) <= 2 or not all(
                        re.fullmatch(r'(?:[01]\d|2[0-3]):[03]0', t) for t in fee):
                    raise ValueError
                question = f'When is {name} free?' if lang=='English' else f'{name} कब मिलेंगे?'
            else:
                fee = data['fee']
                if type(fee) is not int or not 0 <= fee <= 999999:
                    raise ValueError
                kind = 'consultation' if name.startswith('Dr. ') else 'service'
                question = f'What is the fee for {name}?' if lang == 'English' else f'{name} की फीस कितनी है?'
        except (ValueError, TypeError, KeyError, TimeoutError):
            return self.send_error(400)
        prompt = example(lang, question, kind, name, fee)['messages'][0]['content']
        if not busy.acquire(False):
            return self.send_error(503)
        try:
            reply = generate(prompt)
        except RuntimeError:
            return self.send_error(503)
        finally:
            busy.release()
        self.send_json(200, dict(reply=reply))


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 8788), Handler)
    base, tok = load_model('gemma-3-4b-it')
    base.model.vision_tower = None
    model = PeftModel.from_pretrained(base, '.runtime/vani-v8').eval()
    generate('Hello')
    print('Vani v8 ready on 127.0.0.1:8788', flush=True)
    server.serve_forever()
