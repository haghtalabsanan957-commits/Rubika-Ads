# Rubika Bot API bridge

This service uses the Python package `rubka` (Rubika Bot API client library), not phone-number login or an unofficial user-session scraper.

- Install: `pip install -r requirements.txt`
- Run: `uvicorn main:app --host 0.0.0.0 --port 8000`
- Internal routes are protected by `RUBIKA_BRIDGE_SECRET`.
- `POST /internal/validate` verifies a bot token using `Robot(token=...).get_me()`.
- `POST /internal/send` sends only to explicitly selected group IDs after the user confirms permission. It caps a batch at 10 groups and waits 30 seconds between destinations.
- Text uses `send_message`, image uses `send_image`, and video is sent as a document using `send_document`, following the published Rubka method reference.

Users must create their bot through Rubika's bot service and add that bot to each destination group with the permissions required to post. Do not collect a user's Rubika account password, OTP, or personal session string. Never send to groups without explicit authorization. This bridge does not bypass Rubika limits or moderation.
