# Vani project handover

Start here on a new laptop. The backup contains the working source and V8 adapter checkpoints. Keep it private. It excludes credentials, patient databases, virtual environments, downloaded base weights and Git history.

## Restore on Windows

1. Extract the archive. Open PowerShell at the directory containing this page. Keep the original archive until the checks below pass.
2. Create a Python virtual environment named `.venv` and install `requirements-server.txt`. Install Node 22.22 or later. In `web/call` run `npm ci` then `npm run build`. Return to the project root.
3. Copy `model-backup/vani-v8` into `.runtime/vani-v8`. Use a compatible NVIDIA machine for model inference. Create a separate `.venv-training` and use the captured package versions in `model-backup/training-packages.txt` as a reference. Install the appropriate CUDA build of PyTorch for that machine.
4. Run `.\.venv-training\Scripts\python.exe ai/download.py` with internet access. It downloads pinned Gemma and Qwen bases. Only Gemma 3 4B is needed by V8. The adapter alone cannot serve requests.
5. Follow [local startup](ai/LOCAL_V8.md). Test English first, ask when Dr. Sharma is available, then say �Book the second one�. Use fictional details. Verify Hindi switching and test cancelling a bed hold at OTP.

## Pending work in order

- Verify the private GitHub upload and restore from a clean checkout. Confirm checkpoint files and synthetic datasets are included. Never push the whole runtime directory.
- Test real microphones, background noise, English and Hindi doctor names, times, interruption, and the 400 ms silence target. Review unexpected questions during booking. Kannada training remains paused.
- Review the source changes relative to deployed revision 96948336. Confirm staff authentication and sign-in. Keep the existing production remote unchanged.
- Set up separate Render, Vercel and Atlas staging resources. Test backups, recovery, concurrency, double booking, expiration, cancellations, waitlists and dashboard refresh.
- Verify sandbox OTP, payment callbacks, duplicate delivery, email, worker retries and reconciliation with test recipients.
- Provision private inference if online V8 is needed. Measure latency, load and fallback behavior. Review data handling, obtain hospital approval, rehearse rollback and supervise the pilot.

See [production status](PRODUCTION_STATUS.md) for test results, known incidents, commands and release checks. The last local run passed 200 Python and 53 client tests plus standalone SQLite reservation checks. No new production deployment was made.

