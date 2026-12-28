"""Synthetic V6 appointment changes. No real appointments or patient records."""
import json
import random
from pathlib import Path
from dialogue import BASE, read


def replay(rows):
    rng = random.Random(606)
    mixed = list(rows)
    for version, count in [(1, 25), (3, 90), (4, 45), (5, 90)]:
        old = read(version)
        for lang in ('English', 'Hindi'):
            mixed.extend(rng.sample([m for m in old if f'only in {lang},' in m[0]['content']], count))
    rng.shuffle(mixed)
    assert len(mixed) == 3000
    return mixed


def build():
    rng = random.Random(605)
    seen = {m[0]['content'] for v in range(1,6) for m in read(v)}
    held = {r['prompt'] for r in json.loads(Path('ai/grounded-v5.json').read_text(encoding='utf8'))}
    times = [f'{t//12:02}:{t%12*5:02}' for t in range(96,241)]
    rows = []
    for lang in ('English', 'Hindi'):
        hi = lang == 'Hindi'
        def pick(en, hindi):
            return rng.choice((hindi if hi else en).split('|'))

        def add(task, q, answer):
            prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                      f'under 20 words. {task} Do not invent facts. Caller: {q}')
            if prompt in held or prompt in seen:
                return False
            seen.add(prompt)
            rows.append(dict(messages=[dict(role='user',content=prompt),dict(role='assistant',content=answer)]))
            return True

        for i in range(1250):
            while True:
                a,b,old = rng.sample(times,3)
                doctor = 'Dr. '+rng.choice('Sen Khan Roy Shah Bose Iyer Ali Nair Bhat Joshi Mehta Das'.split())
                if i < 600:
                    task = f'Previous options: {a} and {b}. Ask for confirmation of the selected time. Nothing booked.'
                    if i%3 == 0:
                        q = pick('Both are fine with me|Go ahead please|Either time suits|Sounds fine to me|Yes that is fine|Okay please proceed',
                                 'दोनों समय सही हैं|जी कर दीजिए|दोनों में से कोई भी|हाँ आगे बढ़िए|मुझे दोनों ठीक लगते हैं|ठीक है जी')
                        answer = f'{a} या {b}, कौन सा समय चाहिए?' if hi else f'Which time would you prefer, {a} or {b}?'
                    else:
                        if i%3 == 1:
                            t = a
                            q = pick('The first time please|Actually make it the first|First slot for me|I can do the first one|First option please',
                                     'पहले वाले समय पर आ सकता हूँ|पहला समय बुक कीजिए|पहला स्लॉट रखिए|पहले वाला चाहिए|पहला ऑप्शन लूँगा')
                        else:
                            t = b
                            q = pick('The second time please|Actually make it the second|Second slot for me|I can do the second one|Second option please',
                                     'दूसरे वाले समय पर आ सकता हूँ|दूसरा समय बुक कर दो।|दूसरा स्लॉट रखिए|दूसरे वाला चाहिए|दूसरा ऑप्शन लूँगा')
                        answer = f'{t} बजे का समय बुक करूँ?' if hi else f'Shall I book {t}?'
                elif i < 800:
                    task = f'Verified appointment with {doctor} at {old}. Ask before cancelling. No changes made.'
                    q = pick('Cancel that visit please|Please cancel my appointment|I need to cancel it|Cancel my booking',
                             'वह अपॉइंटमेंट रद्द करें|मेरी बुकिंग कैंसल करनी है|इसे रद्द कर दीजिए|अपॉइंटमेंट कैंसल कर दो')
                    answer = f'{doctor} के साथ {old} बजे की मुलाकात रद्द करूँ?' if hi else f'Shall I cancel your {old} appointment with {doctor}?'
                elif i < 1100:
                    task = f'Current appointment: {old}. Verified replacement options: {a} and {b}. Ask before moving. No changes made.'
                    if i%3 == 0:
                        q = pick('I need to change it|Can we move it?|A different time please','समय बदलना है|इसे आगे पीछे कर सकते हैं?|दूसरा समय मिल सकता है क्या?')
                        answer = f'{a} या {b}, कौन सा समय चाहिए?' if hi else f'Which time would you prefer, {a} or {b}?'
                    else:
                        if i%3 == 1:
                            t = a
                            q = pick('Move it to the first|First option works|Change to the first slot','पहले समय पर कर दें|पहला वाला रखिए|पहले स्लॉट में बदलें')
                        else:
                            t = b
                            q = pick('Move it to the second|Second option works|Change to the second slot','दूसरे समय पर कर दें|दूसरा वाला रखिए|दूसरे स्लॉट में बदलें')
                        answer = f'{old} की जगह {t} बजे का समय कर दूँ?' if hi else f'Shall I move your appointment from {old} to {t}?'
                else:
                    task = f'Previous options: {a} and {b}. Earlier preference: {a}. Nothing booked. Confirm latest choice.'
                    if i%2:
                        t = b
                        q = pick('On second thought take the other one|Switch to the second please|Actually the second works better',
                                 'मन बदल गया, दूसरा रखिए|अब दूसरा समय चाहिए|दूसरा वाला बेहतर रहेगा')
                    else:
                        t = a
                        q = pick('Keep my original choice|Stick with the first|My earlier choice works',
                                 'पहला ही रहने दें|जो पहले चुना था वही चाहिए|मेरी पहली पसंद रहने दें')
                    answer = f'{t} बजे का समय बुक करूँ?' if hi else f'Shall I book {t}?'
                if add(task,q,answer):
                    break
    assert len(seen) == 10000 and len(rows) == 2500
    assert all(0 < len(r['messages'][1]['content'].split()) < 20 for r in rows)
    rng.shuffle(rows)
    (BASE/'v6.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')


if __name__ == '__main__':
    build()
