"""Shared formatting for synthetic training and read-only hospital queries."""
import json
import random
from pathlib import Path


def example(lang, question, kind, name, value):
    hi = lang == 'Hindi'
    if lang not in ('English', 'Hindi'):
        raise ValueError(lang)
    if value is None:
        fact = f'Unverified {kind} for {name}. Offer staff help.'
        answer = ('अभी पुष्टि नहीं हो पा रही है। स्टाफ़ से बात करवाऊँ?' if hi
                  else "I can't verify that right now. Would you like to speak with staff?")
    elif kind == 'slots':
        fact = f'Verified times for {name}: {", ".join(value)}. Offer only these.'
        answer = (f'{name} के लिए {" या ".join(value)} बजे का समय है।' if hi
                  else f'{name} is available at {" or ".join(value)}.')
    elif kind == 'beds':
        fact = f'Verified available beds in {name}: {value}. No reservation.'
        answer = (f'{name} में अभी {value} बेड खाली हैं।' if hi
                  else f'Available beds in {name} right now: {value}.')
    elif kind in ('consultation', 'service'):
        fact = f'Verified {kind} fee for {name}: INR {value}.'
        answer = (f'{name} की फीस {value} रुपये है।' if hi
                  else f'The fee for {name} is {value} rupees.')
    else:
        raise ValueError(kind)
    prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
              f'under 20 words. {fact} Do not invent facts. Caller: {question}')
    return dict(messages=[dict(role='user', content=prompt), dict(role='assistant', content=answer)])


def build():
    rng = random.Random(73)
    base = Path('ai/datasets')
    seen = {json.loads(line)['messages'][0]['content'] for v in ('v1', 'v2')
            for line in (base / (v+'.jsonl')).read_text(encoding='utf8').splitlines()}
    rows = []
    for lang in ('English', 'Hindi'):
        hi = lang == 'Hindi'
        doctors = ['Dr '+n for n in 'Sen Jain Roy Ali Das Patel Khan Iyer Bhat Bose Mehta Singh Verma Joshi'.split()]
        for kind, names, count, en, hindi in [
            ('slots', doctors, 210, 'When is {} free?|Any openings with {}?|Can I see {}?|What times does {} have?', '{} कब मिलेंगे?|{} का समय बताइए|{} से मिलना है|{} का कोई स्लॉट है?'),
            ('consultation', doctors, 174, 'What does {} charge?|How much to see {}?|Consultation fee for {}?', '{} की फीस क्या है?|{} को दिखाने का कितना लगेगा?|{} की फीस बताइए'),
            ('service', ['ECG','MRI','X-ray','CT scan','CBC','Ultrasound','Blood test','Echo'], 156, 'Price for {}?|How much is an {}?|What do you charge for {}?|Cost of {} please', '{} का खर्च कितना है?|{} की कीमत बताएं|{} का कितना लगेगा?|{} की फीस क्या है?'),
            ('beds', ['General','Private','ICU','Pediatric','Maternity','Semi-private'], 138, 'Any beds in {}?|How many beds are free in {}?|Check {} beds please|Is there space in {}?', '{} में बेड हैं?|{} में कितने बेड खाली हैं?|{} में जगह है?|{} में बेड मिलेगा?')
        ]:
            added = 0
            while added < count:
                name = rng.choice(names)
                question = rng.choice((hindi if hi else en).split('|')).format(name)
                if rng.random() < .13:
                    value = None
                elif kind == 'slots':
                    value = sorted(f'{t//4:02}:{t%4*15:02}' for t in rng.sample(range(32,81), rng.choice([1,2])))
                elif kind == 'beds':
                    value = rng.randrange(13)
                else:
                    value = 50*rng.randint(4, 35 if kind == 'consultation' else 120)
                row = example(lang, question, kind, name, value)
                key = row['messages'][0]['content']
                if key not in seen:
                    seen.add(key)
                    rows.append(row)
                    added += 1
    rng.shuffle(rows)
    assert len(rows) == 1356 and len(seen) == 3000
    (base/'v3.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf8')


if __name__ == '__main__':
    build()
