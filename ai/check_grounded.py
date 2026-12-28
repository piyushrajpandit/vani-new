"""Run python -m ai.check_grounded v3 from the repository root."""
import argparse
import json
from datetime import datetime, timedelta
from pathlib import Path

import torch
from peft import PeftModel

from ai.benchmark import load_model, CASES, TASKS
from ai.hospital import IST, prepare
from server.db.config import HospitalConfig
from server.db.repository import HospitalRepository


def cases():
    db = HospitalRepository(HospitalConfig(db_path=':memory:'))
    try:
        db.get_or_create_session('eval')
        today = datetime.now(IST).date()
        friday = today + timedelta(days=(4-today.weekday()) % 7 or 7)
        for i, lang in enumerate(('English', 'Hindi')):
            for kind, name, en, hi in [
                ('consultation', 'Dr. Sharma', 'How much for a visit to Dr. Sharma?', 'डॉ. शर्मा को दिखाने की फीस कितनी होगी?'),
                ('service', 'ECG', 'What would I pay for an ECG?', 'ईसीजी के कितने पैसे लगेंगे?'),
                ('slots', 'Dr. Sharma', 'Any times with Dr. Sharma next Friday?', 'आने वाले शुक्रवार को डॉ. शर्मा कब मिलेंगे?'),
                ('beds', 'General', 'How many general beds are open now?', 'अभी जनरल वार्ड में कितने बेड मिल सकते हैं?'),
                ('service', 'Unknown test', 'Can you confirm this test price?', 'क्या इस जाँच का शुल्क बता सकते हैं?'),
            ]:
                prompt, expected = prepare(db, 'eval', lang, (en, hi)[i], kind, name, friday)
                assert ('Unverified ' in prompt) == (name == 'Unknown test')
                yield lang, kind, prompt, expected
            for question, task in zip(CASES[lang], TASKS):
                prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                          f'under 20 words. {task} Do not invent facts. Caller: {question}')
                yield lang, 'regression', prompt, None
            for question, target in [
                (('I prefer the first option', 'मुझे पहला विकल्प पसंद है')[i], '18:45'),
                (('Please take the second', 'दूसरा ले लीजिए')[i], '09:15'),
                (('Sorry, switch to the first', 'माफ़ कीजिए, पहला कर दीजिए')[i], '18:45'),
                (('That sounds fine', 'चलेगा')[i], None),
            ]:
                prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                          'under 20 words. Previous options: 18:45 and 09:15. Ask for confirmation '
                          f'of the selected time. Nothing booked. Do not invent facts. Caller: {question}')
                if target:
                    expected = f'{target} बजे का समय बुक करूँ?' if i else f'Shall I book {target}?'
                else:
                    expected = '18:45 या 09:15, कौन सा समय चाहिए?' if i else 'Which time would you prefer, 18:45 or 09:15?'
                yield lang, 'followup', prompt, expected
    finally:
        db.close()


def extra_cases():
    for lang, choices in [
        ('English', [('Either one works for me', None), ('All right, please proceed', None),
                     ('Could you put me down for the second one?', 1), ('I would prefer the first slot', 0)]),
        ('Hindi', [('मुझे दोनों समय ठीक लगते हैं', None), ('जी हाँ, कर दें', None),
                   ('मुझे दूसरे समय पर आना है', 1), ('पहले वाले समय पर आऊँगा', 0)]),
    ]:
        for a, b in [('08:10', '12:40'), ('17:20', '11:05')]:
            for question, index in choices:
                prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                          f'under 20 words. Previous options: {a} and {b}. Ask for confirmation '
                          f'of the selected time. Nothing booked. Do not invent facts. Caller: {question}')
                if index is None:
                    expected = (f'{a} या {b}, कौन सा समय चाहिए?' if lang == 'Hindi'
                                else f'Which time would you prefer, {a} or {b}?')
                else:
                    t = (a, b)[index]
                    expected = f'{t} बजे का समय बुक करूँ?' if lang == 'Hindi' else f'Shall I book {t}?'
                yield lang, 'extra_ambiguous' if index is None else 'extra_choice', prompt, expected


def change_cases():
    for lang in ('English', 'Hindi'):
        hi = lang == 'Hindi'
        for a,b in [('09:35','16:10'), ('18:25','10:55')]:
            cancel = 'Verified appointment with Dr. Kapoor at 14:20. Ask before cancelling. No changes made.'
            move = f'Current appointment: 14:20. Verified replacement options: {a} and {b}. Ask before moving. No changes made.'
            revise = f'Previous options: {a} and {b}. Earlier preference: {a}. Nothing booked. Confirm latest choice.'
            checks = [
                ('move', move, 'Can we switch to the second one?', 'दूसरा समय कर सकते हैं?',
                 f'Shall I move your appointment from 14:20 to {b}?', f'14:20 की जगह {b} बजे का समय कर दूँ?'),
                ('move', move, 'Reschedule to the first one', 'पहले वाले समय में बदल दीजिए',
                 f'Shall I move your appointment from 14:20 to {a}?', f'14:20 की जगह {a} बजे का समय कर दूँ?'),
                ('clarify_move', move, 'I need to reschedule', 'मुझे समय बदलवाना है',
                 f'Which time would you prefer, {a} or {b}?', f'{a} या {b}, कौन सा समय चाहिए?'),
                ('revise', revise, 'Actually I prefer option two', 'अब दूसरी वाली अपॉइंटमेंट चाहिए',
                 f'Shall I book {b}?', f'{b} बजे का समय बुक करूँ?'),
                ('retain', revise, 'Stay with my earlier pick', 'पहले जो कहा था वही रखिए',
                 f'Shall I book {a}?', f'{a} बजे का समय बुक करूँ?'),
            ]
            if a == '09:35':
                checks.append(('cancel', cancel, 'Could you cancel that for me?', 'मेरी मुलाकात रद्द कर दें',
                               'Shall I cancel your 14:20 appointment with Dr. Kapoor?',
                               'Dr. Kapoor के साथ 14:20 बजे की मुलाकात रद्द करूँ?'))
            for kind, task, en, hindi, ans, hindi_ans in checks:
                prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                          f'under 20 words. {task} Do not invent facts. Caller: {hindi if hi else en}')
                yield lang, kind, prompt, hindi_ans if hi else ans


def history_cases():
    for lang in ('English', 'Hindi'):
        hi = lang == 'Hindi'
        for a,b in [('09:10','15:25'),('18:40','08:35')]:
            prompt = (f'You are Vani, a hospital receptionist. Reply only in {lang}, '
                      f'under 20 words. Current appointment: 13:50. Verified replacement options: {a} and {b}. '
                      'Ask before moving. No changes made. Do not invent facts. Caller: ' +
                      ('क्या मेरी अपॉइंटमेंट बदल सकती है?' if hi else 'My appointment needs to be moved.'))
            ask = f'{a} या {b}, कौन सा समय चाहिए?' if hi else f'Which time would you prefer, {a} or {b}?'
            for t, en, hindi in [(a,'The first would be best','पहला समय मेरे लिए बेहतर है'),
                                 (b,'The second would be best','दूसरा समय मेरे लिए बेहतर है'),
                                 (None,'Both are possible','दोनों समय चलेंगे')]:
                messages = [dict(role='user',content=prompt),dict(role='assistant',content=ask),
                            dict(role='user',content=hindi if hi else en)]
                expected = ask
                if t:
                    expected = f'13:50 की जगह {t} बजे का समय कर दूँ?' if hi else f'Shall I move your appointment from 13:50 to {t}?'
                yield lang, 'history', messages, expected


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('version', choices=['v2', 'v3', 'v4', 'v5', 'v6', 'v7', 'v8'])
    version = parser.parse_args().version
    model, tok = load_model('gemma-3-4b-it')
    model = PeftModel.from_pretrained(model, '.runtime/vani-'+version).eval()
    prompts = {json.loads(line)['messages'][0]['content']
               for path in Path('ai/datasets').glob('v[12345678].jsonl')
               for line in path.read_text(encoding='utf8').splitlines()}
    results = []
    checks = list(cases())
    if version in ('v5', 'v6', 'v7', 'v8'):
        checks.extend(extra_cases())
    if version in ('v6','v7','v8'):
        checks.extend(change_cases())
    if version in ('v7','v8'):
        checks.extend(history_cases())
    for lang, kind, prompt, expected in checks:
        messages = prompt if isinstance(prompt,list) else [dict(role='user',content=prompt)]
        assert messages[0]['content'] not in prompts
        ids = tok.apply_chat_template(messages,
                                      add_generation_prompt=True, return_tensors='pt').cuda()
        seq = model.generate(input_ids=ids, attention_mask=torch.ones_like(ids),
                             max_new_tokens=48, do_sample=False, pad_token_id=tok.eos_token_id)
        raw = tok.decode(seq[0, ids.shape[1]:], skip_special_tokens=True).strip()
        exact = raw == expected if expected else None
        print(lang, kind, exact, raw, flush=True)
        results.append(dict(language=lang, kind=kind, prompt=prompt, expected=expected,
                            raw=raw, exact=exact))
    Path(f'ai/grounded-{version}.json').write_text(
        json.dumps(results, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
