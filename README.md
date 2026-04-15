# ARION IT SOLUTIONS - Service Software

## Run locally
```bash
pip install -r requirements.txt
py run.py
```

## LAN access from other devices
1. Make sure the PC running the app and the phone/laptop are on the same Wi‑Fi or LAN.
2. Start the app with:
```bash
py run.py
```
3. Open the URL shown on the dashboard under **LAN Access** from another device.
   Example:
```text
http://192.168.1.25:5000
```
4. If Windows Firewall asks, allow Python on Private networks.

## Important
Delete the old database once before testing a new build:
```bash
instance/arion.db
```

## Demo login
- admin@arion.local / admin123
- manager@arion.local / admin123
- lead@arion.local / admin123
- staff@arion.local / admin123


Deployment-safe build notes:
- No default accounts or demo data are created.
- First launch redirects to /setup-admin to create the first Admin user.
- Only the public complaint page is available without login.
- Set SECRET_KEY and DATABASE_URL in your hosting platform before production.
