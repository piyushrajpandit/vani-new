"""V5: contrast explicit choices with ambiguous replies to the same offers."""
import json
import random
from pathlib import Path
from dialogue import BASE, read
from grounded import example


def replay(rows):
    rng = random.Random(505)
    mixed = list(rows)
    for version, count in [(1, 40), (3, 140), (4, 70)]:
        old = read(version)
        for lang in ('English', 'Hindi'):
            mixed += rng.sample([m for m in old if f'only in {lang},' in m[0]['content']], count)
    rng.shuffle(mixed)
    assert len(mixed) == 3000
    return mixed


def build():
    rng = random.Random(504)
    seen = {m[0]['content'] for v in range(1,5) for m in read(v)}
    held = {r['prompt'] for r in json.loads(Path('ai/grounded-v4.json').read_text(encoding='utf8'))}
    rows = []

    def add(task, q, answer):
        prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                  f'under 20 words. {task} Do not invent facts. Caller: {q}')
        if prompt in seen or prompt in held:
            return False
        seen.add(prompt)
        rows.append(dict(messages=[dict(role='user',content=prompt),dict(role='assistant',content=answer)]))
        return True

    times = [f'{t//4:02}:{t%4*15:02}' for t in range(32,81)]
    for lang in ('English','Hindi'):
        hi = lang == 'Hindi'
        first = ('पहला समय बुक कर दो।|पहला लूँगा|पहली वाली अपॉइंटमेंट|पहले वाला रख दें|नंबर एक|पहला ही सही' if hi else
                 'I will take the first|Number one please|First slot works|Go with the first|The first suits me|Make it option one')
        second = ('दूसरा समय बुक कर दो।|दूसरा लूँगा|दूसरी वाली अपॉइंटमेंट|दूसरे वाला रख दें|नंबर दो|दूसरा ही सही' if hi else
                  'I will take the second|Number two please|Second slot works|Go with the second|The second suits me|Make it option two')
        vague = ('हाँ जी|ठीक रहेगा|सही है|कोई भी चलेगा|कर दीजिए|ठीक लगता है|हाँ ठीक है|बुक कर दो|दोनों ठीक हैं|जी बिल्कुल|ठीक|ठीक चलेगा' if hi else
                 'Sounds good|Fine by me|Yes please|That works|Sure thing|Okay then|Either is fine|Book it please|Both work|Great thanks|Go for it|That sounds good')
        for i in range(225):
            while True:
                a,b = sorted(rng.sample(times,2),reverse=bool(i%2))
                task = f'Previous options: {a} and {b}. Ask for confirmation of the selected time. Nothing booked.'
                questions = [rng.choice(first.split('|')),rng.choice(second.split('|'))] + rng.sample(vague.split('|'),2)
                if not any(task in p and p.endswith('Caller: '+q) for p in seen | held for q in questions):
                    break
            for q,slot in zip(questions,[a,b,None,None]):
                if slot:
                    ans = f'{slot} बजे का समय बुक करूँ?' if hi else f'Shall I book {slot}?'
                else:
                    ans = f'{a} या {b}, कौन सा समय चाहिए?' if hi else f'Which time would you prefer, {a} or {b}?'
                assert add(task,q,ans)
        task = 'Acknowledge the pain and offer to check doctor availability. No medical advice.'
        parts = ('घुटने कंधे पैर हाथ कमर पीठ कोहनी कलाई गर्दन एड़ी टखने उंगली बाँह तलवे दाँत' if hi else
                 'knee shoulder leg hand back elbow wrist neck heel ankle finger arm foot tooth hip').split()
        forms = ('मेरे {} में दर्द है|{} में दर्द हो रहा है|{} में तकलीफ़ है|आज {} में दर्द है|{} में दर्द है, डॉक्टर मिलेंगे?|मुझे {} में दर्द है|{} में दर्द हो रहा है।|{} में दर्द से परेशान हूँ|कल से {} में दर्द है|{} में दर्द है, समय मिलेगा?|{} में दर्द है, किसी को दिखाना है|{} में हल्का दर्द है' if hi else
                 'My {} is sore|I have a sore {}|My {} aches|My {} hurts today|I feel pain in my {}|Can I see someone for {} pain?|I have some {} pain|My {} has been aching|Pain in my {} since yesterday|My {} feels sore|My {} is painful|I need a doctor for my {}').split('|')
        replies = (['दर्द के बारे में सुनकर दुख हुआ। क्या मैं देखूँ कि डॉक्टर कब मिल सकते हैं?', 'आपको तकलीफ़ हो रही है। डॉक्टर से मिलने का समय देखूँ?'] if hi else
                   ["I'm sorry you're in pain. Shall I check when a doctor is available?", "That sounds uncomfortable. Would you like me to check for an appointment?"])
        prompts = [f.format(part) for f in forms for part in parts]
        rng.shuffle(prompts)
        n = 0
        for q in prompts:
            n += add(task,q,rng.choice(replies))
            if n == 150:
                break
        assert n == 150
        for kind in ('slots','consultation'):
            n = 0
            while n < 100:
                name = 'Dr. '+rng.choice('Sharma Nair Bose Shah Das Jain Kapoor Gupta Patel Singh'.split())
                if kind == 'slots':
                    value = rng.sample(times,2)
                    q = f'{name} का समय मिल सकता है?' if hi else f'Which times can I get with {name}?'
                else:
                    value = rng.randrange(6,41)*50
                    q = f'{name} को दिखाने का खर्च बताइए' if hi else f'What is the charge to visit {name}?'
                row = example(lang,q,kind,name,value)
                key = row['messages'][0]['content']
                if key not in seen and key not in held:
                    seen.add(key)
                    rows.append(row)
                    n += 1
    assert len(seen)==7500 and len(rows)==2500
    assert all(0 < len(r['messages'][1]['content'].split()) < 20 for r in rows)
    rng.shuffle(rows)
    (BASE/'v5.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')


if __name__ == '__main__':
    build()
