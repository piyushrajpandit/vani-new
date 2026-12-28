"""Build v4 with explicit in-call context and separate replay."""
import json
import random
from pathlib import Path
from grounded import example

BASE = Path('ai/datasets')


def read(v):
    return [json.loads(line)['messages'] for line in
            (BASE/f'v{v}.jsonl').read_text(encoding='utf8').splitlines()]


def mix_replay(rows):
    rng = random.Random(406)
    rows = rows.copy()
    for v, count in [(1, 60), (2, 36), (3, 105)]:
        old = read(v)
        for lang in ('English', 'Hindi'):
            rows.extend(rng.sample([m for m in old if f'only in {lang},' in m[0]['content']], count))
    rng.shuffle(rows)
    assert len(rows) == 2402
    return rows


def build():
    rng = random.Random(405)
    seen = {m[0]['content'] for v in (1, 2, 3) for m in read(v)}
    held = {r['prompt'] for r in json.loads(Path('ai/grounded-v3.json').read_text(encoding='utf8'))}
    rows = []
    for lang in ('English', 'Hindi'):
        hi = lang == 'Hindi'
        for i in range(1000):
            while True:
                doctor = 'Dr '+rng.choice('Kapoor Nair Shah Kumar Roy Iyer Singh Jain Khanna Gupta Das Bhat Joshi Khan'.split())
                a, b = [f'{t//4:02}:{t%4*15:02}' for t in rng.sample(range(32,81), 2)]
                if i < 500:
                    task = f'Previous options: {a} and {b}. Ask for confirmation of the selected time. Nothing booked.'
                    if i < 400:
                        first = i % 2 == 0
                        slot = a if first else b
                        if hi:
                            choices = ['पहला समय चुनिए','पहला वाला बुक करें','पहला ठीक है','दूसरा नहीं, पहला'] if first else ['दूसरा समय चाहिए','दूसरा वाला बुक करें','दूसरा ठीक है','पहला नहीं, दूसरा']
                        else:
                            choices = ['The first one please','Book the first one.','Option one works','Actually the first instead'] if first else ['The second one please','Book the second one.','Option two works','Actually the second instead']
                        q = rng.choice(choices)
                        answer = f'{slot} बजे का समय बुक करूँ?' if hi else f'Shall I book {slot}?'
                    else:
                        q = rng.choice(['वही बुक कीजिए','हाँ','ठीक है'] if hi else ['Yes','That one','Go ahead'])
                        answer = f'{a} या {b}, कौन सा समय चाहिए?' if hi else f'Which time would you prefer, {a} or {b}?'
                elif i < 700:
                    task = f'Verified {doctor} slots today: {a} and {b}. Offer both exactly as written.'
                    q = rng.choice([f'{doctor} कब मिलेंगे?', 'आज कौन से समय खाली हैं?'] if hi else [f'When can I see {doctor}?','What about today?'])
                    answer = f'{doctor} आज {a} या {b} बजे मिलेंगे।' if hi else f'{doctor} is available today at {a} or {b}.'
                elif i < 800:
                    task = f'Previous doctor: {doctor}. Verified appointment at {a}. Ask before cancelling.'
                    q = rng.choice(['इसे रद्द करना है','मैं नहीं आ पाऊँगा'] if hi else ['Please cancel it','I cannot make it'])
                    answer = f'{doctor} के साथ {a} बजे की मुलाकात रद्द करूँ?' if hi else f'Shall I cancel your {a} appointment with {doctor}?'
                else:
                    kind = 'consultation' if i < 900 else 'slots'
                    value = rng.randrange(5,41)*50 if i < 900 else [a,b]
                    q = ('उनकी फीस कितनी है?' if hi else 'How much does that doctor charge?') if i < 900 else ('उनका समय बताइए' if hi else 'When are they free?')
                    row = example(lang, q, kind, doctor, value)
                if i < 800:
                    prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                              f'under 20 words. {task} Do not invent facts. Caller: {q}')
                    row = dict(messages=[dict(role='user', content=prompt),dict(role='assistant', content=answer)])
                key = row['messages'][0]['content']
                if key not in seen and key not in held:
                    seen.add(key)
                    rows.append(row)
                    break
    assert len(seen) == 5000 and len(rows) == 2000
    assert all(0 < len(r['messages'][1]['content'].split()) < 20 for r in rows)
    rng.shuffle(rows)
    (BASE/'v4.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')


if __name__ == '__main__':
    build()
