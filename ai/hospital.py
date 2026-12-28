"""Read-only adapter for resolved requests. Caller routing stays upstream."""
from datetime import datetime, timedelta, timezone
from sqlite3 import OperationalError

from ai.grounded import example
from server.db.repository import ProviderOutageError

IST = timezone(timedelta(hours=5, minutes=30))


def lookup(repo, session, kind, name, day=None):
    """Return facts only for a unique, exact hospital directory match."""
    key = name.strip().casefold()
    if not key:
        return None
    if kind == 'beds':
        result = repo.query_bed_availability(session, ward_type=key)
        if not result['stale']:
            return result['summary_by_ward'].get(key, {}).get('available')
        return None
    if kind == 'service':
        directory = repo.get_hospital_directory(session)
        if directory['hospital'].get('currency') != 'INR':
            return None
        rows = directory['services']
    elif kind in ('consultation', 'slots'):
        rows = repo.get_doctor_fees(session)
    else:
        raise ValueError(kind)
    matches = [row for row in rows if row['name'].casefold() == key]
    if len(matches) != 1:
        return None
    match = matches[0]
    if kind != 'slots':
        return match['fee_inr'] if match.get('currency', 'INR') == 'INR' else None
    if not day:
        return None
    now = datetime.now(IST)
    times = set()
    for row in repo.query_doctor_availability(session, doctor_name=match['name']):
        if row['doctor_id'] != match['doctor_id'] or row['status'] != 'available':
            continue
        start = datetime.fromisoformat(row['starts_at_iso'])
        if start.tzinfo and start > now and start.astimezone(IST).date() == day:
            times.add(start.astimezone(IST).strftime('%H:%M'))
    return sorted(times)[:2] or None


def prepare(repo, session, lang, question, kind, name, day=None):
    try:
        value = lookup(repo, session, kind, name, day)
    except (ProviderOutageError, OperationalError):
        value = None
    row = example(lang, question, kind, name, value)
    prompt, expected = row['messages']
    return prompt['content'], expected['content']


def respond(generate, repo, session, lang, question, kind, name, day=None):
    """Reject altered facts, extra claims and invented booking confirmations."""
    prompt, expected = prepare(repo, session, lang, question, kind, name, day)
    if 'Unverified ' in prompt:
        return expected
    reply = generate(prompt).strip()
    return reply if reply == expected else expected
