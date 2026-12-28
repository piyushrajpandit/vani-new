# Vani v8 local appointment and fee demo

Run these commands in separate PowerShell windows from the repository root.
Leave PORT and RENDER unset. The model stays in GPU memory while the first
window is running.

    $env:HF_HUB_OFFLINE='1'
    .\.venv-training\Scripts\python.exe -u ai/serve_v8.py

Wait for the ready message. Then start the CarePlus app in the second window.

    $env:VANI_DB="$PWD\.runtime\v8-demo.sqlite"
    $env:VANI_LOCAL_V8='1'
    $env:VANI_STORAGE='sqlite'
    $env:VANI_PORT='8789'
    $env:VANI_TTS_MODE='browser'
    .\.venv\Scripts\python.exe -u server/voice/careplus_app.py

For the original React client, run `npm ci` and `npm run build` in `web/call`
with Node 22.22+ before opening [Vani](http://127.0.0.1:8789/). Ask “When is
Doctor Sharma available?” and select an offered time. The original booking
workflow asks for sample patient details, a mock code and final confirmation.
Keep real SMS disabled. Only approved slot and fee wording can carry the Vani v8
label. Other requests use the original app. The desktop microphone meter requests
a final browser transcript after 400 ms of silence when available.

Alternatively open [the separate test page](http://127.0.0.1:8789/v8-test). Choose a doctor or test and language,
press **Ask Vani**, then **Play answer**. Playback uses the browser's speech
engine. The label identifies v8 or the original CarePlus response.

Use **Use microphone** in a supported browser and say “Dr Sharma” or “डॉक्टर शर्मा”.
Once times appear, press the microphone button again and say “second” or “दूसरा”.
Alternatively choose **Start voice call** to listen after each spoken reply.
Say “confirm booking” or “पुष्टि करें” to save the appointment for the fictional
Vani Demo patient, or “cancel” or “रद्द करें” to discard the pending choice.
**End call** stops listening. It does not cancel an already submitted booking.
The browser may send audio to its speech provider. Buttons work without audio.
The local POST /api/v8/availability route issues a single-use confirmation token
valid for two minutes. POST /api/v8/decision rechecks the slot and fee inside
a transaction. Writes are restricted to the local v8-demo.sqlite database.
There is no identity verification, real patient registration, payment or SMS.

The loopback service exposes GET /health, POST /slots and POST /fee on port 8788.
The app sends the language and either a service with a fee or a doctor with
available times. It accepts approved wording with unchanged facts.
Use synthetic data only. This development server has no remote authentication.
Stop both processes with Ctrl+C. Restart CarePlus without VANI_LOCAL_V8 to
disable the integration.
