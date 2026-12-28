# Vani release and incident guide

**28 December 2026 · Release on hold**  
Use this page at the start of each work session. Keep patient details, recordings, OTPs, tokens, provider keys and raw logs out of this file.

## Where things run

| Environment | Entry point | What it does |
|---|---|---|
| Original app on this PC | [Call](http://127.0.0.1:8789/) · [Booking history](http://127.0.0.1:8789/?dashboard=bookings) | CarePlus with local SQLite in `.runtime/v8-demo.sqlite`, mock OTP and opt-in v8 wording |
| Simplified demo | [Voice check](http://127.0.0.1:8789/v8-test) | Fictional doctor reservations without identity verification. No bed booking here. |
| Model on this PC | [Health](http://127.0.0.1:8788/health) | Local Gemma 3 4B + `.runtime/vani-v8`. English and Hindi fee and appointment wording only. Keep on loopback. |
| Existing hosted service | [Render readiness](https://vani-rfih.onrender.com/ready) · [Vercel readiness](https://vani-sepia-five.vercel.app/ready) | Both reported ready, MongoDB and booking enabled on revision `96948336`. This is a point-in-time public check. |

Local main at inspection was `cf0a05dd` plus workspace changes. The working tree now includes the 17 verified files changed across eight upstream commits through `96948336`. Pre-merge originals are under `.runtime/premerge-96948336`. Git history was not advanced. Before staging, create a reviewed branch from current upstream and carry over the local diff. Exclude local databases, backups, generated models and credentials. No deployment, migration or change to hosted patient records was made during this review. Local reservations never appear in Atlas.

**Next action** — The release owner needs to provide access to an isolated Render service, Vercel preview and Atlas test database. Verify staff authorization first. Local tests previously reproduced anonymous staff access. The patched public service requires a configured `VANI_ADMIN_TOKEN` of at least 32 characters. Check denied and authorized requests on staging. Hosted exposure is unknown.

## Release sequence

Planning estimate from the start of this review, assuming a small team, prompt environment access and an available hospital reviewer. Allow 1–2 weeks for a supervised pilot and 3–6 weeks total for production. Re-estimate after staging. Account approvals, data agreements or telephony setup may extend this.

| Order | Work and owner | Exit evidence |
|---|---|---|
| 1 | Engineering · local verification | Build React, run offline suites, verify access denial, English/Hindi speech and booking persistence. Record counts below. |
| 2 | Operator · staging | Connect Render, Vercel and Atlas. Compare revisions, select a separate staging project and disposable database, save rollback revision and verify a recoverable backup. Check secrets in the provider dashboard only. |
| 3 | Backend · database | Validate configuration, rehearse additive migrations and the worker. Race two sessions for the same bed and time. Check restart, expiration, cancellations and dashboard updates. Do not run demo seeds against live data. |
| 4 | Integrations · test providers | Verify OTP retries, staff authorization, payment capture, duplicate callbacks, email receipts, failed jobs and reconciliation. Use test keys and authorized test recipients. |
| 5 | Voice · hosted inference | Provision authenticated private GPU inference if v8 will be used. Keep local demo routes off. Send only approved structured facts. Confirm timeout fallback, wrong-slot rejection, and that no model output can directly book or take payment. |
| 6 | Hospital reviewer · pilot | Test real microphones, noisy calls, Hindi names and times, interruption, handoff and urgent-call routing. Review data handling, operator access, accessibility, response latency and concurrency results. |
| 7 | Release owner · rollout | Obtain release approval, deploy a small supervised cohort, watch errors and booking/payment discrepancies, expand only after review. Record actual revision and rollback owner. |

## Troubleshooting

| Symptom | Check | Recovery |
|---|---|---|
| Bed missing | Check which environment was used and the booking status. The earlier B04 hold ended at OTP and was cancelled. | Start a fresh reservation. Verify the code, review details, confirm and wait for a reference. ICU or Emergency may need approval. Never restore an expired hold manually. |
| Caller sees a hold | A hold expires or is released on call end. Payment holds can have a separate deadline. | Keep the call open through verification. Check payment status before retrying a payment. |
| No reply | Check the app health and browser network status for session, call and ask. Check the optional GPU service separately. | Restart local services using the guide below. Avoid retrying uncertain writes. Check the original reference first. |
| Wrong language or time | Check the selected microphone language, transcript, offered date and IST time. Browser recognition varies by device. | Select Hindi or English before calling, repeat the exact time or type it. Recheck the spoken summary before confirming. |
| Staff page returns 403 | Check staff authentication and the configured admin token. | Use authorized staff access. Do not put a token into the client bundle or enable anonymous access. |
| Payment pending | Check the session-owned payment, provider status and worker delivery history. | Reconcile capture and receipts. Do not charge twice or rely on a spoken payment claim. |

## Stop and rollback

Stop new bookings if access control fails, the wrong patient or slot is shown, a double booking occurs or payment states disagree. Preserve anonymized evidence. Drain calls, pause the worker, switch to the previously verified application revision and reconcile outstanding jobs and provider events. Never roll back live data just to undo a code change.

## References

- [Local startup and model controls](ai/LOCAL_V8.md)
- [Render, Vercel, Atlas and rollback instructions](PRODUCTION_DEPLOYMENT.md)
- [Booking release plan](BOOKING_RELEASE_PLAN.md)
- [V8 evaluation results](ai/grounded-v8.json) · 53 of 68 scored prompts matched exactly, six additional prompts were unscored. These are synthetic checks.

## Verification log

Run English first on each release, followed by Hindi and other supported languages. A fresh local browser starts with English (India). A previously saved local language takes precedence. Change it in the Language menu.

| Date | Evidence | Result |
|---|---|---|
| 2026-12-28 | Voice timing and staff preflight | 200 Python and 53 client tests passed. Build and simulated English Chrome selection passed. Ordinary turns target 400 ms of quiet. Personal details retain 900 ms in recording mode or native browser timing. The threshold excludes network and reply latency. |
| 2026-12-28 | Standalone SQLite reservation checks | Two callers competed for the last private bed. Only one acquired the hold. Release, reservation, admission, discharge and cleaning checks passed. Repeat on isolated Atlas before release. |
| 2026-12-28 | English-first rerun | 199 backend and 51 client tests passed. Production build passed. Simulated Chrome speech selected Dr. Sharma’s second offered time and reached patient name entry. A negative request did not select a slot in the unit test. No appointment was created by the browser check. |
| 2026-12-28 | Staging configuration | Local check blocked by missing storage mode, Atlas URI and database, booking workflow, session secret and Twilio credentials with an OTP sender or Verify service. Configure securely in staging and rerun the command below there. Hosted settings remain unknown. |
| 2026-12-28 | Frontend microphone, voice, phone, reply and reminder suites | 50 passed. TypeScript and Vite build passed. Browser speech requests consent. |
| 2026-12-28 | Selected Python suites with SQLite and test providers | 198 passed. Includes ending twice at OTP, payment holds, dashboard refresh, access controls, negative age rejection and multilingual replies. |
| 2026-12-28 | Local Chrome with simulated Hindi transcripts | Sharma alternative resolved, second slot selected, patient name requested, English and Hindi switching passed. Physical microphone and hosted GPU still untested. |
| 2026-12-28 | Booking routing | Named appointment requests proceed to time selection. A selected doctor follow-up such as “Book him” can start an email form when email is configured. |
| 2026-12-28 | Public readiness | Render and Vercel agree on revision. Remote configuration and rollout remain unverified. |

For each incident add the date, environment, revision, symptom, reproduction with fictional input, expected and actual results, remediation, verification and owner. Record the next unresolved task before handoff.

## Repeat the local checks

In staging, run `python scripts/check_deployment_config.py --feature booking --feature staff` before integration testing. Add `--feature payments --feature email` when enabled. This checks settings without contacting providers. Verify denied and authorized staff requests separately. The staff API uses a bearer token. Confirm the staff sign-in workflow before a dashboard rollout.

For the physical microphone check, use fictional details. Ask about Dr. Sharma and Dr. Verma, select a time, pause between digits, interrupt playback and end a call at OTP. Repeat in a noisy room. Log clipped words, incorrect slots and elapsed time to first audible reply separately from silence detection.

Run in a fresh PowerShell at the project root with test credentials only, the local Python environment and Node dependencies installed.

```powershell
$env:PYTHONUTF8='1'
$env:VANI_STORAGE='sqlite'
$env:PYTHONPATH="$PWD;$PWD\server\voice;$PWD\tests"
.\.venv\Scripts\python.exe -B -m unittest test_public_booking test_public_workflow test_deployment_diagnostics test_deployment_startup test_production_launcher test_payment_jobs test_storage_transactions test_multilingual_transcription test_multilingual_replies test_request_cancellation test_v8_local test_v8_demo_booking test_vani_grounded test_reminders test_render_public test_waitlist test_waitlist_http test_speech_queue test_tts_runtime test_grounded_conversation
$env:Path="$PWD\.runtime\node-v22.16.0-win-x64;$env:Path"
node.exe --test tests/test_voice_client.cjs tests/test_phone_client.cjs tests/test_reminder_client.cjs tests/test_multilingual_microphone.mjs tests/test_reply_messages.mjs
Set-Location web/call
npm.cmd run build
```
