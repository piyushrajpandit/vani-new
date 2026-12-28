"""Build a small corrective set from synthetic, ordered slot lists."""
import json
from pathlib import Path

rows = []


def add(language, task, question, reply):
    prompt = (f'You are Vani, a hospital receptionist. Reply only in {language}, '
              f'under 20 words. {task} Do not invent facts. Caller: {question}')
    assert 0 < len(reply.split()) < 20
    rows.append(dict(messages=[dict(role='user', content=prompt), dict(role='assistant', content=reply)]))


for language, first, second, response in [
    ('English', ['First please', 'Option one', 'Take the first slot'],
     ['Option two', 'The second slot please', 'Number two'], 'Shall I book {}?'),
    ('Hindi', ['पहला समय', 'पहला विकल्प चाहिए', 'पहला वाला रखिए'],
     ['दूसरा वाला चाहिए', 'नंबर दो', 'दूसरा विकल्प रखिए'], '{} बजे का समय बुक करूँ?'),
    ('Kannada', ['ಮೊದಲ ಸಮಯ ಬೇಕು', 'ಒಂದನೇ ಆಯ್ಕೆ', 'ಮೊದಲನೆಯದನ್ನು ಬುಕ್ ಮಾಡಿ'],
     ['ಎರಡನೇ ಆಯ್ಕೆ', 'ಎರಡನೆಯದು', 'ಎರಡನೇ ಸಮಯ ಬೇಕು'], '{}ಕ್ಕೆ ಸಮಯ ಕಾಯ್ದಿರಿಸಲೇ?'),
]:
    for i in range(6):
        times = [f'{8+i:02}:20', f'{14+i}:40']
        if i % 2:
            times.reverse()
        task = (f'Previous options: {times[0]} and {times[1]}. '
                'Ask for confirmation of the selected time. Nothing booked.')
        for slot, variants in zip(times, [first, second]):
            for question in variants:
                add(language, task, question, response.format(slot))

for part in 'ಕೈ ತಲೆ ಬೆನ್ನು ಕಿವಿ ಹೊಟ್ಟೆ ಕುತ್ತಿಗೆ ಭುಜ ಮೊಣಕಾಲು ಹಲ್ಲು ಸೊಂಟ ಮಣಿಕಟ್ಟು ಹಿಮ್ಮಡಿ'.split():
    for question, answer in [
        ('ನನ್ನ {} ನೋಯುತ್ತಿದೆ.', 'ನಿಮಗೆ ನೋವಾಗಿದೆ ಎಂದು ಕೇಳಿ ಬೇಸರವಾಯಿತು. ವೈದ್ಯರು ಯಾವಾಗ ಸಿಗುತ್ತಾರೆ ಎಂದು ನೋಡಲೇ?'),
        ('ನನಗೆ {} ನೋವು ಇದೆ.', 'ನೋವಿನಿಂದ ತೊಂದರೆಯಾಗುತ್ತಿದೆ ಎಂದು ಕೇಳಿ ಬೇಸರವಾಯಿತು. ವೈದ್ಯರನ್ನು ಭೇಟಿಯಾಗಲು ಸಮಯ ನೋಡಲೇ?'),
        ('{} ನೋವಿದೆ, ವೈದ್ಯರು ಸಿಗುತ್ತಾರಾ?', 'ನಿಮಗೆ ನೋವಾಗಿದೆ ಎಂದು ಕೇಳಿ ಬೇಸರವಾಯಿತು. ವೈದ್ಯರ ಭೇಟಿಗೆ ಸಮಯ ನೋಡಲೇ?'),
    ]:
        add('Kannada', 'Acknowledge the pain and offer to check doctor availability. No medical advice.',
            question.format(part), answer)

held = json.loads(Path('ai/gemma-3-4b-it-vani-v1.json').read_text(encoding='utf8'))
prompts = {r['messages'][0]['content'] for r in rows}
assert len(prompts) == len(rows) == 144
assert prompts.isdisjoint(r['prompt'] for r in held)
Path('ai/datasets/v2.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf8')
