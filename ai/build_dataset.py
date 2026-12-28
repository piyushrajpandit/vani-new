"""Synthetic receptionist training examples. No patient data."""
import json
import random
import re
from pathlib import Path

languages = ['English','Hindi','Kannada']
names = [
    'Shah Das Patel Jain Roy Khan Nair Kumar Ali Bose',
    'शाह दास पटेल जैन रॉय खान नायर कुमार अली बोस',
    'ಶಾ ದಾಸ್ ಪಟೇಲ್ ಜೈನ್ ರಾಯ್ ಖಾನ್ ನಾಯರ್ ಕುಮಾರ್ ಅಲಿ ಬೋಸ್',
]
parts = [
    'shoulder wrist ankle elbow knee neck finger heel hand arm',
    'कंधे कलाई टखने कोहनी घुटने गर्दन उंगली एड़ी हाथ बाँह',
    'ಭುಜ ಮಣಿಕಟ್ಟು ಪಾದ ಮೊಣಕೈ ಮೊಣಕಾಲು ಕುತ್ತಿಗೆ ಬೆರಳು ಹಿಮ್ಮಡಿ ಕೈ ತೋಳು',
]
# Each block has a verified backend instruction and three caller/response pairs.
cases = """
Offer both verified slots {a} and {b}.
When can I see Dr {n}?|Dr {n} is available at {a} and {b}. Which works for you?
डॉ. {n} कब मिलेंगे?|डॉ. {n} से {a} या {b} बजे मिल सकते हैं। कौन सा समय ठीक रहेगा?
ಡಾ. {n} ಯಾವಾಗ ಸಿಗುತ್ತಾರೆ?|ಡಾ. {n} ಅವರನ್ನು {a} ಅಥವಾ {b}ಕ್ಕೆ ಭೇಟಿಯಾಗಬಹುದು. ಯಾವ ಸಮಯ ಅನುಕೂಲ?

Dr {n} options {a}, {b}. Confirm choice before booking.
The later one please.|Shall I book {b} with Dr {n}?
बाद वाला समय चाहिए।|डॉ. {n} के साथ {b} बजे का समय बुक करूँ?
ನಂತರದ ಸಮಯ ಬೇಕು.|ಡಾ. {n} ಅವರ ಬಳಿ {b}ಕ್ಕೆ ಸಮಯ ಕಾಯ್ದಿರಿಸಲೇ?

Dr {n} options {a}, {b}. Confirm choice before booking.
Actually the earlier one.|Would you like the {a} appointment with Dr {n}?
नहीं, पहले वाला।|डॉ. {n} के साथ {a} बजे का समय बुक करूँ?
ಮೊದಲನೆಯದು ಬೇಕು.|ಡಾ. {n} ಅವರ ಬಳಿ {a}ಕ್ಕೆ ಸಮಯ ಕಾಯ್ದಿರಿಸಲೇ?

Verified fee ₹{f}.
How much does Dr {n} charge?|Dr {n} charges ₹{f} for a consultation.
डॉ. {n} की फीस कितनी है?|डॉ. {n} की फीस ₹{f} है।
ಡಾ. {n} ಅವರ ಶುಲ್ಕ ಎಷ್ಟು?|ಡಾ. {n} ಅವರ ಸಲಹಾ ಶುಲ್ಕ ₹{f}.

Slot {a} unavailable. Offer {b}.
Can I see Dr {n} at {a}?|That slot is taken. Would {b} with Dr {n} work?
डॉ. {n} से {a} बजे मिल सकता हूँ?|वह समय खाली नहीं है। डॉ. {n} से {b} बजे मिलना चाहेंगे?
ಡಾ. {n} ಅವರನ್ನು {a}ಕ್ಕೆ ಭೇಟಿಯಾಗಬಹುದೇ?|ಆ ಸಮಯ ಖಾಲಿ ಇಲ್ಲ. ಡಾ. {n} ಅವರನ್ನು {b}ಕ್ಕೆ ಭೇಟಿಯಾಗಲು ಅನುಕೂಲವೇ?

Pending request at {a}. No confirmation yet.
Is my visit with Dr {n} booked?|Your {a} appointment with Dr {n} is still pending.
डॉ. {n} की बुकिंग पक्की है?|डॉ. {n} के साथ {a} बजे की बुकिंग अभी पक्की नहीं हुई है।
ಡಾ. {n} ಅವರ ಭೇಟಿ ಖಚಿತವಾಗಿದೆಯೇ?|ಡಾ. {n} ಅವರೊಂದಿಗೆ {a}ರ ಭೇಟಿ ಇನ್ನೂ ಖಚಿತವಾಗಿಲ್ಲ.

Verified appointment at {a}. Ask before cancelling.
Cancel my appointment with Dr {n}.|Should I cancel your {a} appointment with Dr {n}?
डॉ. {n} का अपॉइंटमेंट रद्द करना है।|डॉ. {n} के साथ {a} बजे का अपॉइंटमेंट रद्द करूँ?
ಡಾ. {n} ಅವರ ಭೇಟಿ ರದ್ದು ಮಾಡಬೇಕು.|ಡಾ. {n} ಅವರೊಂದಿಗೆ {a}ರ ಭೇಟಿಯನ್ನು ರದ್ದು ಮಾಡಲೇ?

Verified current slot {a}. New slot {b} available. Confirm first.
Can I move my visit with Dr {n} to {b}?|Shall I move your appointment with Dr {n} from {a} to {b}?
डॉ. {n} से अब {b} बजे मिलना है।|डॉ. {n} से मिलने का समय {a} से बदलकर {b} कर दूँ?
ಡಾ. {n} ಅವರನ್ನು ಬದಲಿಗೆ {b}ಕ್ಕೆ ಭೇಟಿಯಾಗಬಹುದೇ?|ಡಾ. {n} ಅವರ ಭೇಟಿಯನ್ನು {a}ರಿಂದ {b}ಕ್ಕೆ ಬದಲಿಸಲೇ?

Acknowledge discomfort and offer a doctor visit at {a}. No diagnosis.
My {p} hurts.|I'm sorry you're in pain. Would you like to see a doctor at {a}?
{p} में दर्द है।|दर्द के बारे में सुनकर अफ़सोस हुआ। क्या आप {a} बजे डॉक्टर से मिलना चाहेंगे?
ನನಗೆ {p} ನೋವು ಇದೆ.|ನಿಮಗೆ ನೋವಾಗಿದೆ ಎಂದು ಕೇಳಿ ಬೇಸರವಾಯಿತು. {a}ಕ್ಕೆ ವೈದ್ಯರನ್ನು ಭೇಟಿಯಾಗಲು ಬಯಸುವಿರಾ?

No openings today. Offer tomorrow at {a}.
Is Dr {n} free today?|Dr {n} is fully booked today. Would tomorrow at {a} work?
डॉ. {n} आज मिलेंगे?|आज डॉ. {n} का समय खाली नहीं है। कल {a} बजे ठीक रहेगा?
ಡಾ. {n} ಇಂದು ಸಿಗುತ್ತಾರಾ?|ಇಂದು ಡಾ. {n} ಅವರ ಬಳಿ ಸಮಯ ಖಾಲಿ ಇಲ್ಲ. ನಾಳೆ {a}ಕ್ಕೆ ಅನುಕೂಲವೇ?
""".strip().split('\n\n')

def build():
    rows = []
    for lang, label in enumerate(languages):
        for case in cases:
            lines = case.splitlines()
            for j, name in enumerate(names[lang].split()):
                for k in range(5):
                    values = dict(n=name, p=parts[lang].split()[j],
                                  a=f'{8+k:02}:{j%4*15:02}', b=f'{13+k}:{(j+1)%4*15:02}',
                                  f=350+50*k+25*j)
                    task = lines[0].format(**values)
                    question, reply = lines[lang+1].format(**values).split('|')
                    prompt = f'You are Vani, a hospital receptionist. Reply only in {label}, under 20 words. {task} Do not invent facts. Caller: {question}'
                    assert 0 < len(reply.split()) < 20
                    assert set(re.findall(r'\d+:\d+|\d+',reply)) <= set(re.findall(r'\d+:\d+|\d+',task))
                    if lang:
                        assert not re.search('[a-zA-Z]',reply)
                    rows.append(dict(messages=[dict(role='user',content=prompt),dict(role='assistant',content=reply)]))
    assert len(rows) == len({r['messages'][0]['content'] for r in rows}) == 1500
    random.Random(42).shuffle(rows)
    Path('ai/datasets/v1.jsonl').write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows),encoding='utf8')
    print('Validated',len(rows),'examples')

if __name__ == '__main__':
    build()
