"""Opt-in fee phrasing. Never send transcripts, session data or patient details."""
import http.client
import json
import re
import secrets
import threading
import time
from pathlib import Path

DEMO_DB = Path(__file__).resolve().parents[2]/'.runtime'/'v8-demo.sqlite'
pending = {}
guard = threading.Lock()
offers = {}
slot_worker = threading.Lock()
slot_cache = {}


def slot_wording(lang,name,times):
    """Limit the wait for optional wording. Always revalidate against fresh slots."""
    key=(lang,name,tuple(times))
    with guard:
        if key in slot_cache:
            return slot_cache[key]
    if not slot_worker.acquire(False):
        return None
    done=threading.Event()
    def load():
        try:
            raw=infer('/slots',dict(lang=lang,name=name,times=times))
            if isinstance(raw,str):
                with guard:
                    if len(slot_cache)>=128:
                        slot_cache.pop(next(iter(slot_cache)))
                    slot_cache[key]=raw
        finally:
            slot_worker.release()
            done.set()
    threading.Thread(target=load,daemon=True).start()
    done.wait(1.5)
    with guard:
        return slot_cache.get(key)


def forget(sid):
    with guard:
        return offers.pop(sid,None)


def local_turn(sid,question,lang):
    """Resolve local directory questions and pass selections to normal booking."""
    import care, booking
    prior = forget(sid)
    if lang=='hinglish':
        lang='hi'
    if not sid or lang not in ('en','hi') or not demo_enabled():
        return None
    with care.connect(readonly=True) as c:
        if c.select('booking_calls',['state'],{'session':sid}).fetchone():
            return None
    q=re.sub(r'(?<=\d)\.(?=\d)',':',question.lower())
    q=' '.join(re.sub(r'[.?!।,]','',q).split())
    q=q.translate(str.maketrans('०१२३४५६७८९','0123456789'))
    q=re.sub(r'^(?:जी |कृपया |मुझे बताइए |बताइए |क्या आप बता सकते हैं कि |क्या )','',q)
    q=re.sub(r'^(?:डाक्टर|डॉक्टर|डॉ)\s*','doctor ',q)
    q=re.sub(r'^(doctor )?शरमा(?= |$)',r'\1शर्मा',q)
    q=re.sub(r'^(doctor )?वरमा(?= |$)',r'\1वर्मा',q)
    q=re.sub(r' जी(?= |$)','',q)
    q=re.sub(r' (?:कब|किस समय|कितने बजे|किस टाइम) (?:मिलते हैं|मिलेंगे|मिलेंगे मुझे|आते हैं|आएंगे|आएँगे|बैठते हैं|उपलब्ध (?:हैं|होंगे)|(?:अवेलेबल|अवेलिबल|फ्री|खाली|available) (?:है|हैं|होंगे))$',' कब मिलेंगे',q)
    q=re.sub(r' (?:कब (?:हैं|मिलेंगे)|का (?:टाइम|समय) (?:क्या है|बताइए|बताओ)|से कब मिल सकत[ाी] हूँ|kab (?:milenge|available (?:hai|hain)|aayenge))$',' कब मिलेंगे',q)
    names={'sharma':'Sharma','shama':'Sharma','shar ma':'Sharma','शर्मा':'Sharma',
           'verma':'Verma','varma':'Verma','वर्मा':'Verma','singh':'Singh','सिंह':'Singh',
           'gupta':'Gupta','गुप्ता':'Gupta','kumar':'Kumar','कुमार':'Kumar'}
    match=re.fullmatch(r'(?:(?:when is|when can i see|when|is|show openings for) )?'
                       r'(?:doctor |dr |डॉक्टर |डॉ )?(.+?)(?: is available| available| free| कब मिलेंगे| कब उपलब्ध हैं)?',q)
    doctor=names.get(match[1]) if match else None
    if doctor:
        result=appointment(dict(doctor=doctor,lang=lang))
        offer=result.pop('offer',None)
        if offer:
            with guard:
                if len(offers)>=512:
                    offers.pop(next(iter(offers)))
                offers[sid]=(time.monotonic()+120,offer)
        return dict(result,topic='doctors',source='CarePlus',detectedLang=lang)
    if not prior or time.monotonic()>=prior[0]:
        return None
    offer=prior[1]
    times=offer['times']
    ordinal=re.fullmatch(r'(?:(?:please )?(?:book|select|choose|reserve) )?(?:the )?(first|second)(?: one| slot| option| time)?(?: please)?',q)
    if ordinal:
        q=ordinal[1]
    q=re.sub(r'^(?:मुझे |मेरे लिए |कृपया )','',q)
    q=re.sub(r' (?:बुक कर दो|बुक कर दीजिए|कर दीजिए|कर दो|रखिए|रख दो|चाहिए|ठीक है|सही है|वाला ठीक है)$','',q)
    if q in ('first','first one','the first one','first please','पहला','पहला वाला','पहले वाला','पहला समय','पहला स्लॉट','pehla','pehla wala'):
        index=0
    elif q in ('second','second one','the second one','second please','दूसरा','दूसरा वाला','दूसरे वाला','दूसरा समय','दूसरा स्लॉट','dusra','dusra wala'):
        index=1
    else:
        words='one two three four five six seven eight nine ten eleven twelve'.split()
        hindi='एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह'.split()
        numbers={w:str(i) for group in (words,hindi) for i,w in enumerate(group,1)}
        numbers.update({'पांच':'5','छः':'6','छे':'6'})
        period=re.match(r'^(सुबह|शाम|दोपहर) (?:के )?',q)
        if period:q=q[period.end():]
        q=re.sub(r' (?:वाला|का समय|का स्लॉट)$','',q)
        q=' '.join(numbers.get(w,w) for w in q.split()).replace(' thirty',':30')
        q=re.sub(r'^(?:साढ़े|साढे|साढ़े) (\d+)',r'\1:30',q)
        q=re.sub(r'^(\d+) बजकर (?:तीस|30) मिनट$',r'\1:30',q)
        if period and re.fullmatch(r'\d{1,2}(?::\d\d)?(?: बजे)?',q):
            q=q.removesuffix(' बजे')+(' am' if period[1]=='सुबह' else ' pm')
        clock=re.fullmatch(r'(?:(?:at|my preferred time is|my preferable time is|book) )?(\d{1,2})(?::(\d\d))?\s*(am|pm)?(?: ?ist| बजे)?(?: please)?',q)
        if clock:
            h=int(clock[1])
            if clock[3] and 1<=h<=12:
                h=h%12+(12 if clock[3]=='pm' else 0)
            elif clock[3]:
                h=-1
            candidates=[i for i,t in enumerate(times) if t[3:]==(clock[2] or '00') and
                        (int(t[:2])==h or (not clock[3] and h in range(1,13) and int(t[:2])%12==h%12))]
            index=candidates[0] if len(candidates)==1 else -1
        elif q in ('yes','yes please','okay','confirm','both','either','हाँ','ठीक है'):
            index=-1
        else:
            return None
    if not 0<=index<len(times):
        with guard:
            offers[sid]=prior
        return dict(reply=('समय चुनें: ' if lang=='hi' else 'Please choose a listed time: ')+
                    ', '.join(times)+' IST.',topic='doctors',source='CarePlus',detectedLang=lang)
    # services.route validates the exact date and slot and collects patient details.
    request=f"book appointment with doctor {offer['doctor']} on {offer['day']} at {times[index]}"
    return booking.turn(sid,request,'doctors',lang)


def demo_enabled():
    import care, storage
    return storage.backend()=='sqlite' and care.db.resolve()==DEMO_DB and not DEMO_DB.is_symlink()


def decide(data):
    import care, services
    token, action = data.get('token'), data.get('action')
    if not demo_enabled() or not isinstance(token,str) or action not in ('confirm','discard'):
        raise ValueError
    with guard:
        entry = pending.pop(token,None)
    if not entry or time.monotonic() >= entry[0]:
        return dict(reply='Selection expired or already used. Check availability again.',expired=True)
    _,hi,details,summary = entry
    if action=='discard':
        return dict(reply='चयन हटा दिया गया।' if hi else 'Selection cleared. Nothing booked.')
    ref = care.transact(lambda c: services.apply(c,details))
    if not ref:
        return dict(reply='समय या फीस बदल गई है। फिर से पूछें।' if hi else
                    'The slot or fee changed. Please check again.')
    return dict(reference=ref,reply=(f'डेमो बुकिंग {ref} हो गई। {summary}' if hi else
                                      f'Demo booking {ref} confirmed. {summary}'))


def phrase(result):
    lang = result.get('detectedLang')
    if lang not in ('en','hi') or any(result.get(k) for k in (
            'safety','step','booking','handoff','link','paidReference','receptionReference')):
        return result
    match = re.fullmatch(r'(Blood test|X-ray|ECG|Ultrasound|MRI|CT scan|ईसीजी|एमआरआई|खून की जाँच) (?:costs |का शुल्क )([0-9]{1,6}) (?:rupees|रुपये)[.।]?',
                         result.get('reply') or '')
    if not match:
        return result
    label, fee = match.groups()
    name = {'ईसीजी':'ECG','एमआरआई':'MRI','खून की जाँच':'Blood test'}.get(label,label)
    reply = infer('/fee',dict(name=name,fee=int(fee),lang=lang))
    allowed = (f'The fee for {name} is {fee} rupees.', f'{name} costs {fee} rupees.') if lang == 'en' else (
        f'{name} की फीस {fee} रुपये है।', f'{name} का शुल्क {fee} रुपये है।')
    return dict(result,reply=reply.replace(name,label),replyModel='vani-v8') if reply in allowed else result


def infer(path,data):
    client = http.client.HTTPConnection('127.0.0.1',8788,timeout=8)
    try:
        client.request('POST',path,json.dumps(data),{'Content-Type':'application/json'})
        response = client.getresponse()
        if response.status != 200:
            return None
        return json.loads(response.read(1024))['reply']
    except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
        return None
    finally:
        client.close()


def appointment(data):
    """Read-only demo. Reject stale lists rather than moving a choice to another time."""
    import care, services
    import datetime as dt
    lang, doctor = data.get('lang'), data.get('doctor')
    if lang not in ('en','hi') or doctor not in ('Sharma','Verma','Singh','Gupta','Kumar'):
        raise ValueError
    hi = lang=='hi'
    now = care.now()
    with care.connect(readonly=True) as c:
        doc = c.select('doctors',None,where={'name':{'$eq':doctor}}).fetchone()
        if not doc:
            raise ValueError
        for offset in range(8):
            day = now.date()+dt.timedelta(days=offset)
            if str(day.weekday()) not in doc[3]:
                continue
            times = []
            for minute in range(doc[4]*60,doc[5]*60,30):
                label = f'{minute//60:02}:{minute%60:02}'
                stamp = services.epoch(str(day),label)
                if stamp>now.timestamp() and services.available(c,dict(service='Doctor',resource=doc[0]),stamp):
                    times.append(label)
                    if len(times)==2:
                        break
            if times:
                break
        else:
            return dict(reply='अभी समय उपलब्ध नहीं है।' if hi else 'No openings found in the next eight days.')
    name = 'Dr. '+doctor
    offer = dict(doctor=doctor,day=str(day),times=times)
    choice = data.get('choice')
    if choice is not None:
        if data.get('offer')!=offer:
            return dict(reply='समय बदल गए हैं। फिर से पूछें।' if hi else 'Availability changed. Please check again.')
        if type(choice) is not int or not 0<=choice<len(times):
            raise ValueError
        t = times[choice]
        summary = f'{name}, {day}, {t} IST, {doc[6]} रुपये।' if hi else f'{name}, {day} at {t} IST, {doc[6]} rupees.'
        result = dict(reply=summary+(' कोई बुकिंग नहीं हुई है।' if hi else ' No appointment was booked.'),offer=offer)
        if demo_enabled():
            details = dict(service='Doctor',resource=doc[0],start=services.epoch(str(day),t),
                           fee=doc[6],name='Vani Demo',mobile='')
            token = secrets.token_urlsafe(24)
            with guard:
                now = time.monotonic()
                while pending and (len(pending)>=256 or next(iter(pending.values()))[0]<=now):
                    pending.pop(next(iter(pending)))
                pending[token]=(now+120,hi,details,summary)
            result['token']=token
            result['reply']+=(' डेमो के लिए पुष्टि करें बोलें या रद्द करें।' if hi else
                              ' Say confirm booking or cancel for this demo.')
        return result
    expected = (f'{name} के लिए {" या ".join(times)} बजे का समय है।' if hi else
                f'{name} is available at {" or ".join(times)}.')
    raw = slot_wording(lang,name,times)
    question = 'कौन सा समय चाहिए?' if hi else 'Which time would you prefer?'
    wording = raw if raw==expected else expected
    result = dict(offer=offer,reply=f'{day} IST. {wording} {question}')
    if raw==expected:
        result['replyModel']='vani-v8'
    return result
