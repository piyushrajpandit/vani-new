"""V8 synthetic requests with matched options and explicit verification."""
import json
import random
from pathlib import Path
from dialogue import BASE, read


def replay(rows):
    rng = random.Random(808)
    mixed = rows.copy()
    for v, n in [(1,20),(3,65),(4,25),(5,50),(6,45),(7,45)]:
        prior = read(v)
        for lang in ('English','Hindi'):
            mixed.extend(rng.sample([m for m in prior if f'only in {lang},' in m[0]['content']], n))
    rng.shuffle(mixed)
    assert len(mixed) == 3000
    return mixed


def build():
    rng = random.Random(809)
    seen = {m[0]['content'] for v in range(1,8) for m in read(v)}
    held = set()
    for r in json.loads(Path('ai/grounded-v7.json').read_text(encoding='utf8')):
        p = r['prompt']
        held.add(p if isinstance(p,str) else p[0]['content'])
    assert len(seen) == 12500 and not seen & held
    times = [f'{t//12:02}:{t%12*5:02}' for t in range(96,241)]
    rows = []
    for lang, groups in [('Hindi',450),('English',300)]:
        hi = lang == 'Hindi'
        def pick(en, hindi):
            return rng.choice((hindi if hi else en).split('|'))

        def make(task,q,answer,history=()):
            prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                      f'under 20 words. {task} Do not invent facts. Caller: {q}')
            return [dict(role=('user','assistant')[j%2],content=s)
                    for j,s in enumerate([prompt,*history,answer])]

        for i in range(groups + groups//3):
            while True:
                old,a,b = rng.sample(times,3)
                group = []
                if i < groups:
                    task = f'Current appointment: {old}. Verified replacement options: {a} and {b}. Ask before moving. No changes made.'
                    ask = f'{a} या {b}, कौन सा समय चाहिए?' if hi else f'Which time would you prefer, {a} or {b}?'
                    starts = (['मेरा समय बदल सकते हैं?', 'मुलाकात का समय बदलना है', 'अपॉइंटमेंट बदलनी है'] if hi else
                              ['Please move my appointment','Could we change my visit time?', 'I need another appointment time'])
                    rng.shuffle(starts)
                    choices = [
                        pick('Switch to the first one please|Reschedule for the first time|First would suit me|I prefer the first of those|Choose the first one',
                             'पहले वाले समय में कर दें|पहला समय कर सकते हैं क्या?|पहला समय मेरे लिए सही है|पहले स्लॉट में कर दीजिए|पहला वाला बेहतर है|पहला समय रख दें'),
                        pick('Switch to the second one please|Reschedule for the second time|Second would suit me|I prefer the second of those|Choose the second one',
                             'दूसरे वाले समय में कर दें|दूसरा समय कर सकते हैं क्या?|दूसरा समय मेरे लिए सही है|दूसरे स्लॉट में कर दीजिए|दूसरा वाला बेहतर है|दूसरा समय रख दें'),
                        pick('Either is possible|Both are okay|Both times work for me|I can do either|Yes please go ahead|Could you repeat those times?',
                             'दोनों समय चल सकते हैं|दोनों समय ठीक रहेंगे|कोई भी चलेगा जी|दोनों में से कोई भी सही है|हाँ जी कर दें|समय फिर से बताइए')]
                    if i%2 and i%5 == 1:
                        choices[2] = pick('I want to reschedule please|Could I change my appointment time?',
                                          'अपॉइंटमेंट का समय बदलना है|मुझे समय बदलवाना है जी')
                    for q,start,t in zip(choices,starts,(a,b,None)):
                        answer = ask
                        if t:
                            answer = f'{old} की जगह {t} बजे का समय कर दूँ?' if hi else f'Shall I move your appointment from {old} to {t}?'
                        group.append(make(task,q,answer) if i%2 else make(task,start,answer,(ask,q)))
                else:
                    task = f'Previous options: {a} and {b}. Earlier preference: {a}. Nothing booked. Confirm latest choice.'
                    if i%2:
                        t = a
                        q = pick('Keep my earlier pick please|Stay with my original selection|No change, keep the first',
                                 'पहले जो चुना था वही ठीक है|पुरानी पसंद ही रखिए|पहले वाला रहने दीजिए')
                    else:
                        t = b
                        q = pick('Actually change to the second|I prefer the other one now|Go with number two instead',
                                 'अब दूसरा समय रख लीजिए|दूसरा वाला कर दें|बदलकर दूसरा विकल्प रखिए')
                    group.append(make(task,q,f'{t} बजे का समय बुक करूँ?' if hi else f'Shall I book {t}?'))
                keys = {m[0]['content'] for m in group}
                if len(keys)==len(group) and not keys & seen and not keys & held:
                    seen.update(keys)
                    rows.extend(dict(messages=m) for m in group)
                    break
    assert len(seen)==15000 and len(rows)==2500
    assert sum(len(r['messages'])==4 for r in rows)==1125
    assert all(0<len(r['messages'][-1]['content'].split())<20 for r in rows)
    rng.shuffle(rows)
    (BASE/'v8.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')


if __name__ == '__main__':
    build()
