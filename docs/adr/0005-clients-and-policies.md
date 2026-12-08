# 0005. One client across channels; booking policy

Status: accepted, 2026-12-08

## Identity

A client is a phone number. Every channel resolves to the same `clients` row:

- site: phone plus a one-time code (`CodeSender` port). The demo sender sends nothing and the API
  returns the code (`demo_code`) so the page can show it; a real SMS gateway replaces one class.
  Codes are hashed, expire in 5 minutes, allow 5 attempts and 3 requests per 10 minutes;
- Telegram: the user shares their own contact; Max: contact request button; VK: phone typed in
  the chat. The chat id is stored in `client_accounts (channel, external_id)`.

The site keeps an HttpOnly, SameSite=Lax signed cookie (30 days); the admin panel uses a separate
12-hour staff cookie. Passwords are hashed with scrypt.

## Policy

- Clients cancel or reschedule up to 2 hours before the start (`changeable_until` is returned
  with every booking, so every channel shows the same deadline).
- Reminders 24 h and 2 h before the start are written to an `outbox` table in the same
  transaction as the booking (transactional outbox) and cancelled with it. A worker claims due
  rows with `FOR UPDATE SKIP LOCKED`, delivers them to the booking's channel or any linked
  messenger, falls back to SMS (logged in the demo), and retries with exponential backoff.
- Visit outcomes (`completed`, `no_show`) are set by staff after the start; a barber can mark only
  their own bookings.
