# FaceLedger · Face Recognition Attendance System

A local-only Django and OpenCV demo with dedicated sign-in and sign-up, a daily attendance dashboard, an optional **one-to-one** face self-check, and a manual alternative. The illustrated scanner uses original SVG and CSS depth animation, not a webcam feed. The interface respects the operating system's reduced-motion setting.

## Run locally

Use 64-bit **Python 3.11 or 3.12**. Extract the ZIP, open a terminal in the directory with `manage.py`, then run:

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Use `py -3.11` for the first command if Python 3.11 is installed instead. These commands don't require PowerShell script activation.

### macOS or Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). The optional `seed_demo` command creates a fictional account, **demo / FaceLedger-Demo-42**, with sample attendance history and no biometric data. Skip that command and use **Create an account** to start with an empty history. Set `FACELEDGER_TIME_ZONE` if the default (`Asia/Kolkata`) is not your local attendance day.

## Try the workflows

1. Register or sign in. Registration never creates an admin account or enrolls a face. Use **Check in manually** to record today without a camera.
2. To test face check-in instead, on an account that has **not** checked in today, open **Face self-check**. Choose **Start camera**, capture a still, or choose your own JPEG/PNG portrait (up to 2 MB). Confirm the enrollment consent before submitting.
3. Take another clear, front-facing picture to use **Verify and check in**. OpenCV's YuNet detects one face; SFace aligns it and extracts a feature vector. The server compares that vector only to the current account's stored template.
4. Click **Remove my face template** to stop using facial verification and remove the template. Dated attendance records remain. A database constraint keeps only the first check-in per account per date.

Both weights are included in `model-assets/`; see [model attribution and licenses](model-assets/NOTICE.md). A physical webcam is optional, and the fallback file picker works when camera access is blocked. The browser opens the camera only after you ask and stops it after a snapshot, when you stop it, or when you leave the page. Never upload another person's picture.

## Privacy and scope

- The normal route is manual attendance; a biometric self-check is optional. There is no facial identification search, background capture, camera streaming to the server, or remote scanning.
- Uploads are processed in memory and not written to disk. The SQLite DB holds an encrypted face template, consent timestamp, and attendance entry metadata. Treat the template as sensitive biometric data even though it is not a photograph. Both keys live under the ignored `.local/` directory; lock your workstation and protect the DB and keys. Deleting a template removes it from normal application access, not necessarily all SQLite remnants or copies/backups. Do not keep backups containing real samples for this demo.
- This is an educational demo, not a payroll or access-control system. No liveness or presentation-attack detection is included; a photo can be replayed. The illustrative similarity threshold is not calibrated for real-world attendance, and the model can make mistakes. Do not use it to make disciplinary, payroll, or access decisions.
- Run only on loopback. Do not deploy publicly, use a reverse proxy, expose the port to the LAN, or set up remote tunnels. This would require materially different consent, security, operational control and fairness work. To clear all local app data, stop the server and remove the locally created `db.sqlite3` and `.local/` files.

## Verify

Run `python manage.py check` and `python manage.py test` with the virtual environment's Python. Tests cover login/signup, local-only requests, consent, permission boundaries, the daily constraint, deletion, upload handling, synthetic match/mismatch decisions, real YuNet rejection of a blank image, and SFace inference on a synthetic image. They do not measure recognition accuracy or use anybody's biometric data.

## Admin and audit logs

Run `python manage.py migrate`, then open `/admin/` on this project's address.
For a fresh database, use `python manage.py createsuperuser` and enter a unique
password at the hidden prompt.

- **Audit logs > Request and sign-in events** shows route patterns, response
  statuses, sign-ins, sign-outs, and failed sign-ins. Actor IDs match user IDs.
- **Administration > Log entries** shows changes made through Django Admin.
- Both views are read-only and restricted to superusers. The audit table does
  not store passwords, raw URLs, query parameters, form data, or uploads.
  Static files, routine admin reads, historical logs, and external service logs
  are not collected. Manage the audit table's retention with your database.

Open `/admin/logs/` for the separate, searchable audit dashboard. It combines
app requests, authentication events, and Django Admin changes in a single
timeline. Sign in with the same active Django superuser account.
