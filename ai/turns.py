"""V7: paired choices, clarification, and explicit chat history."""
import json
import random
from pathlib import Path
from dialogue import BASE, read


def replay(rows):
    rng = random.Random(707)
    mixed = rows.copy()
    for v, n in [(1,25),(3,80),(4,30),(5,60),(6,55)]:
        prior = read(v)
        for lang in ('English','Hindi'):
            mixed.extend(rng.sample([m for m in prior if f'only in {lang},' in m[0]['content']], n))
    rng.shuffle(mixed)
    assert len(mixed) == 3000
    return mixed


def build():
    rng = random.Random(708)
    seen = {m[0]['content'] for v in range(1,7) for m in read(v)}
    held = {r['prompt'] for r in json.loads(Path('ai/grounded-v6.json').read_text(encoding='utf8'))}
    rows = []
    times = [f'{t//12:02}:{t%12*5:02}' for t in range(96,241)]
    for lang in ('English','Hindi'):
        hi = lang == 'Hindi'
        def pick(en, hindi):
            return rng.choice((hindi if hi else en).split('|'))

        for i in range(1250):
            while True:
                a,b,old = rng.sample(times,3)
                choice = i%3
                t = (a,b,None)[choice]
                ask = f'{a} या {b}, कौन सा समय चाहिए?' if hi else f'Which time would you prefer, {a} or {b}?'
                history = []
                if i < 1050:
                    move = i < 600 or i >= 900
                    if move:
                        task = f'Current appointment: {old}. Verified replacement options: {a} and {b}. Ask before moving. No changes made.'
                    else:
                        task = f'Previous options: {a} and {b}. Ask for confirmation of the selected time. Nothing booked.'
                    if choice == 0:
                        q = pick('Could I have the first time?|First one suits me|Please choose the first slot|I want option one|Can we do the first one?',
                                 'पहले वाले समय पर आना है|पहला समय ले सकते हैं क्या?|पहले वाले में कर दीजिए|पहला समय चाहिए|पहला रख लीजिए')
                    elif choice == 1:
                        q = pick('Could I have the second time?|Second one suits me|Please choose the second slot|I want option two|Can we do the second one?',
                                 'दूसरे वाले समय पर आना है|दूसरा समय ले सकते हैं क्या?|दूसरे वाले में कर दीजिए|दूसरा समय चाहिए|दूसरा रख लीजिए')
                    elif move:
                        q = pick('Can I reschedule please?|I want to change the time|I need a new time|Could we reschedule?|I need to move my appointment',
                                 'मेरा समय बदलना है|समय बदल दीजिए|अपॉइंटमेंट का समय बदलवाना है|समय बदल सकते हैं?|मुझे समय बदलना है')
                    else:
                        q = pick('Both times suit me|Go ahead with it|Yes sounds fine|Either one is okay',
                                 'दोनों समय मुझे ठीक लगते हैं|मुझे दोनों समय मंज़ूर हैं|हाँ कर दें|दोनों ही ठीक हैं|मुझे कोई भी समय चलेगा')
                    if i >= 900:
                        history = [ask,q]
                        q = 'समय बदलना है' if hi else 'Can I move my appointment?'
                    if not t:
                        answer = ask
                    elif move:
                        answer = f'{old} की जगह {t} बजे का समय कर दूँ?' if hi else f'Shall I move your appointment from {old} to {t}?'
                    else:
                        answer = f'{t} बजे का समय बुक करूँ?' if hi else f'Shall I book {t}?'
                elif i < 1150:
                    task = f'Previous options: {a} and {b}. Earlier preference: {a}. Nothing booked. Confirm latest choice.'
                    if i%2:
                        q = pick('Change my choice to option two|I now want the second slot','अब दूसरा विकल्प चाहिए|अब दूसरी वाली रखिए')
                        t = b
                    else:
                        q = pick('Keep the one I picked earlier|Stay with my first choice','पहले वाला ही ठीक है|जो चुना था वही रखें')
                        t = a
                    answer = f'{t} बजे का समय बुक करूँ?' if hi else f'Shall I book {t}?'
                else:
                    name = 'Dr. '+rng.choice('Shah Kumar Desai Singh Roy Gupta'.split())
                    task = f'Verified appointment with {name} at {old}. Ask before cancelling. No changes made.'
                    q = pick('Could you please cancel that?|Cancel this for me please','मेरी अपॉइंटमेंट रद्द कर दें|कृपया बुकिंग कैंसल कर दें')
                    answer = f'{name} के साथ {old} बजे की मुलाकात रद्द करूँ?' if hi else f'Shall I cancel your {old} appointment with {name}?'
                prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                          f'under 20 words. {task} Do not invent facts. Caller: {q}')
                if prompt not in seen and prompt not in held:
                    break
            seen.add(prompt)
            messages = [dict(role=('user','assistant')[j%2], content=s)
                        for j,s in enumerate([prompt,*history,answer])]
            rows.append(dict(messages=messages))
    assert len(seen)==12500 and len(rows)==2500
    assert sum(len(r['messages'])==4 for r in rows)==300
    assert all(0<len(r['messages'][-1]['content'].split())<20 for r in rows)
    rng.shuffle(rows)
    (BASE/'v7.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')


if __name__ == '__main__':
    build()
