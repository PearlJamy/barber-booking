# 0008. One dialog engine, thin messenger adapters

Status: accepted, 2026-12-08

## Context

Telegram, VK and Max each get a native bot with the full booking flow (not a web view). The three
platforms differ in keyboards, button limits, callbacks and how a phone number can be obtained.

## Decision

`barber.application.dialog` is a platform-neutral engine:
`Dialog.handle(chat, state, event) -> (state, Screen)`.

- **State** is a small versioned dataclass serialised to JSON in `dialog_sessions`; an unknown
  or broken state restarts the dialog instead of failing.
- **Events**: start, command, button press, text, shared contact (with an `own` flag the adapter
  must prove).
- **Screen** is a view model: Russian text, button rows with payloads of at most 64 bytes, a
  "request contact" flag, a "remove keyboard" flag and a short toast.
- Steps reuse the booking use cases: menu → mode → barber → service → day → time → confirm →
  phone (only for an unlinked chat) → done; "nearest window" asks for days and a part of the day;
  "my bookings" cancels and reschedules within the 2-hour rule.
- Step buttons carry a turn counter, so an old message, a double tap or a forged payload only
  re-renders the current step and can never book twice.
- A per-platform profile holds keyboard limits (VK inline keyboards allow 10 buttons); long lists
  are paged to fit, and tests check every screen against every profile.

Adapters live in `entrypoints/bots/<platform>` (update parsing, rendering) and
`infrastructure/messengers/<platform>` (API clients):

| Platform | Transport | Phone |
|----------|-----------|-------|
| Telegram | aiogram 3, long polling, inline keyboards edited in place | shared contact (accepted only if `contact.user_id == from.id`) or a typed number |
| VK | Bots Long Poll, callback buttons, `sendMessageEventAnswer` | typed number |
| Max | Bot API long polling, `/answers` for callbacks | `request_contact` (accepted only with a valid HMAC signature) or a typed number |

Each bot is its own process (`python -m barber.entrypoints.bots.<platform>`); without a token it
logs one line and exits 0. Updates of one chat are processed in order, chats run in parallel.

## Consequences

- The dialog is tested once, without any platform (`tests/unit/dialog`); adapters only need
  rendering and parsing tests. Max is covered by contract tests against its documented request
  and update shapes, because a real Max bot needs a verified organisation.
- A fourth messenger is a parser, a renderer and a profile.
