# Design direction

Scope: a portfolio demo with a Russian-language UI. It has a public booking site (pick a barber, service and time) and an admin panel (barbers, prices, stats). The goal is a look that does not read as a generic template.

All links were checked on 2026-12-08. "SPA" means the page is a JavaScript shell rendered in the browser.
The tokens in section 3 are implemented in `frontend/src/theme/tokens.css`.

---

## 1. Anti-generic-UI guides and checklists

| # | Name | URL | Check |
|---|------|-----|-------|
| 1 | Impeccable (Paul Bakaus): design skill plus a deterministic slop detector | https://impeccable.style, https://github.com/pbakaus/impeccable | 200 / 200 |
| 2 | Taste Skill (Leonxlnx): anti-slop frontend skill | https://github.com/Leonxlnx/taste-skill, https://tasteskill.dev | 200 / 200 |
| 3 | frontend-design-deslop (samber) | https://github.com/samber/cc-skills/tree/main/skills/frontend-design-deslop | 200 |
| 4 | Refactoring UI (Wathan & Schoger), "Building your color palette" chapter preview | https://www.refactoringui.com/previews/building-your-color-palette | 200 |
| 5 | "9 Tells From Slopstrap's CSS" (DEV) | https://dev.to/alanwest/how-to-make-your-website-not-look-ai-generated-9-tells-from-slopstraps-css-3a73 | 200 |
| 6 | Butterick's Practical Typography, "Typography in ten minutes" | https://practicaltypography.com/typography-in-ten-minutes.html | 200 |

Rules we adopt from each:

1. **Impeccable**
   - No "side-tab" accent borders on cards, no nested cards ("cards in cards"), no hero eyebrow chips, no "01 / 02 / 03" numbered section labels, no italic-serif display words. Its detector flags all of these.
   - Do not give every metric equal weight. A dashboard has one primary figure and smaller secondary ones. Keep radius tokens consistent (one value per role), and check contrast as a number, not by eye.
2. **Taste Skill**
   - No fade-in on scroll for cards, rows or tiles, no parallax on text, no scroll-jacking. Under `prefers-reduced-motion` everything rests and nothing stays hidden.
   - One system: one button pair, one card style, one radius scale, one link style, at most two boxes deep. Controls outside running text are at least 44 px tall. Never use violet or lavender anywhere in the design.
3. **frontend-design-deslop**
   - Set the token table (fonts, a 6-step scale with a stated ratio, a spacing base, at most two radii, one shadow approach, palette roles including `surface`) before building any component. Design the hierarchy in grayscale first and add the accent last, at about 60/30/10.
   - Tables: left-align text, right-align numbers with `tabular-nums`, keep separators light. Never stack a hairline border and a diffuse drop shadow on the same element. Never use a cream/beige background or a radius above 16 px on small cards by reflex.
4. **Refactoring UI**
   - Build 8–10 greys from a very dark grey (not pure black) up to an off-white. Define fixed shades up front instead of generating `lighten()`/`darken()` variants on the fly.
   - Each colour needs 5–9 shades. Use the darkest for text on tints and the lightest for tinted backgrounds. An alert component is a good test of a colour's range.
5. **Slopstrap "9 tells"**
   - Pick one small radius (4–6 px) and use it everywhere. Use solid surfaces with a real border instead of glassmorphism. Use one icon set at a consistent stroke instead of emoji.
   - No fake proof: no status dots wired to nothing, no eyebrow pills, no made-up stats or logo walls. Make callouts a tint plus a label, not a fat coloured left border.
6. **Practical Typography**
   - Web body text is 15–25 px, line-height 1.2–1.45, line length 45–90 characters.
   - Body text decides the overall typographic quality, so tune it first.

Note on "newer slop": two sources (deslop, Slopstrap) warn that beige/cream grounds, italic-serif heroes and tiny grey text are the 2025–2026 version of the purple gradient. That rules out the "vintage barbershop on cream with an italic serif" cliché.

---

## 2. Live barbershop references

Brand sites (strong identity):

### 2.1 Schorem (Rotterdam)
- URL: https://schorembarbier.nl/ (200, about 253 KB). Booking runs on a separate subdomain, `bookings.schorembarbier.nl`.
- Observed: WordPress/WooCommerce. Fonts loaded include Playfair Display, Lato and Josefin Sans plus a Typekit kit. Copy is loud and irreverent ("The Holy Ashtray", "Temple of Groom"). Prices are short and blunt (Cut €48, Beard €38, Cut & Shave €81). Booking starts with the treatment, then the barber.
- Borrow: the voice. Short, confident, slightly rude copy with a strong point of view, where prices read like a board and not like a SaaS pricing table. A barber grid with real portraits.
- Avoid: a single long home page with about 15 stacked sections (promo, academy, collab, reviews, Instagram, products...). It buries the booking path. Also avoid its mix of three or more font families.

### 2.2 Blind Barber (US)
- URL: https://blindbarber.com/ (200, about 375 KB). Shopify, with a "Book Appointment" link in the header and app bookings.
- Observed: Monument Grotesk (Regular / Medium / Semi-Mono) on a near-monochrome palette (#000, #191919, #262626, #f7f7f7, #ccc). Photography carries the colour. Short, punchy copy ("Stay Handsome"). Locations sit under a "Visit" group.
- Borrow: a strict monochrome UI with one grotesque and a semi-mono for small labels and numbers. Imagery does the emotional work and the chrome stays quiet.
- Avoid: e-commerce dominance. The shop crowds out booking, and the founder note and press quotes come before the booking path.

### 2.3 CHOP X CHOP (Russia/CIS chain)
- URL: https://chopchop.one/patriki (200, about 412 KB). Booking opens the YCLIENTS widget (all "Онлайн – запись" buttons point to `#yclients`, and the page links to `n*.yclients.ru/company/.../menu`, `select-master`, `select-city`).
- Observed: built on Tilda. Display font HALVAR (a condensed/wide grotesque family). Near-black #131213 on white, with a signal green #10cb00 and orange #ff6512 as accents. Branch page order: metro, address, hours, then a price list. Prices come in three master tiers in one line: `МАСТЕР / СТАРШИЙ МАСТЕР / АРТ-ДИРЕКТОР`, e.g. "3100/3500/5000 ₽". Ironic copy (Bentley vs. skateboard).
- Borrow: **price depends on the barber's level**, shown inline as tiers. This maps directly to our "barbers + prices" admin model. Contacts come first (metro, address, hours), and the booking CTA appears twice per page, not ten times.
- Avoid: the slash-separated price string ("3100/3500/5000") is hard to scan. Use a real three-column table with headed columns. Avoid two competing accent colours.

### 2.4 Murdock London
- URL: https://www.murdocklondon.com/ (200, about 394 KB). Booking runs on a separate domain (`bookings.murdocklondon.com/webstoreNew/services`). It starts with a service list, and locations have photo tiles (Soho, Covent Garden, Shoreditch, Broadgate).
- Observed: Shopify. Montserrat, with #303030 text and a navy #021d40. Lowercase headings ("barbering. it's what we do best"). Age gate, cookie banner and store selector all as pop-ups.
- Borrow: lowercase, understated headings and a "Meet our barbers" page as its own destination. Location choice is a visual step.
- Avoid: Montserrat (on our banned display list) and pop-up stacking (cookie + age gate + region) before the user can book. Booking also lives in a separate system with a different look, so the brand breaks mid-flow.

Booking flows and widgets:

### 2.5 YCLIENTS widget (the de facto standard in Russia)
- Live widget: https://n10259.yclients.ru/company/29121/menu?o= (200, SPA), linked from CHOP X CHOP. OldBoy (https://oldboybarbershop.com/spb, 200) also loads `yclients.com/widgetJS`.
- Docs: https://support.yclients.ru/32-34-174--ssylka-vidzhet-i-forma-dlya-onlajn-zapisi/ (200) and https://support.yclients.ru/32-34-964--ogranichenie-uslug-po-vremeni-v-onlajn-zapisi/ (200). The second quotes configurable step orders: «Выбор специалиста» — «Выбор даты и времени» — «Выбор услуги», or «Выбор даты и времени» — «Выбор услуги» — «Выбор специалиста». https://partners.yclients.com/self-employed/online-booking (200) gives the default order as «Выберите сотрудника» → «Выберите услугу» → «Выберите дату и время». There is also a «Любой специалист» preset.
- Borrow: **the start menu lets the client choose where to begin** (specialist, service or date/time), and step order is configurable. This is exactly our three booking modes. Use the Russian vocabulary users already know: «Выбрать специалиста», «Любой специалист», «Выбрать дату и время».
- Avoid: the generic widget skin (Inter, rounded cards, a stock blue) that every salon in Russia shares. Avoid modal-in-modal on mobile, where the widget opens as an overlay over a Tilda page.

### 2.6 Booksy (marketplace)
- URL: https://booksy.com/en-us/s/barber-shop (200) and a city listing, https://booksy.com/en-us/s/barber-shop/134598_philadelphia (200).
- Observed: each listing card shows photo, rating and review count, distance and address, then **three featured services with price and duration, each with its own "Book" button**. Variable prices are marked "+". Filters and sort ("Recommended") plus a map view. There are no next-available times on the cards; availability appears only after "Book".
- Borrow: a service row is "name · duration · price · action", and booking can start from a service. Mark variable prices honestly ("от 2 000 ₽" / "+").
- Avoid: badge soup ("Promoted", "Booksy Recommended", "Booksy Pay", "Klarna" on one card), and hiding availability until after a click. We show the next free slot directly.

### 2.7 Fresha (booking platform)
- URLs: https://www.fresha.com/for-business/barber (200). A live venue booking step: https://www.fresha.com/a/shades-nail-bar-worthington-2285-west-granville-road-qvkv3tjm/booking?employeeId=all&entryPoint=venue_team_member_see_all (200, SPA). Settings docs: https://www.fresha.com/help-center/knowledge-base/calendar/22-manage-online-bookings-settings (200).
- Observed: the professional step offers named staff plus "Any professional", subtitled "Maximum availability". These labels come from the search-indexed text of live pages; the raw HTML is a client-rendered shell. The help center documents a minimum notice period (from "Immediately" up to "2 weeks"), a booking window (up to "12 months"), and assignment rules for bookings with no team-member preference.
- Borrow: the subtitle trick. "Любой мастер" is not a lesser option but "больше свободных окон" (more open slots). Lead time and booking window are explicit settings, which we can expose in the admin.
- Avoid: its marketing site's gradient hero and badge walls. Keep only the flow logic.

### 2.8 Setmore booking page
- URL: https://www.setmore.com/features/booking-page (200).
- Observed: services, then team member and time. Individual staff booking pages ("Create team Booking Pages"), a booking policy text (cancellation/arrival), optional deposit, and a confirmation after booking.
- Borrow: a **per-barber direct link** (`/barber/<slug>`) that opens mode 1 with the barber preselected. Show the cancellation policy as one plain sentence before confirming.
- Avoid: the "customise logo and colour" level of branding, where the brand is just a tinted generic template. That is exactly the look we are trying to escape.

Also checked and rejected as primary references: Ruffians (https://ruffians.co.uk/, 200, Shopify plus Zenoti booking, mostly a product store). TOPGUN (https://topgun.ru, 200, redirects to a `.рф` SPA shell with little static content to analyse). getsquire.com (403 to automated clients, not verified). The yclients.com/.ru marketing home (403 to automated clients).

---

## 3. Design direction: "Эмаль" (Enamel Sign)

### 3.1 Tone
City signage, not a vintage saloon. The UI borrows from enamel street and shop plates and the tiled walls of an old-school barbershop: ink on chalk-grey, with one signal-yellow plate that marks the next action. It is calm and blunt. Condensed caps name things, and times and prices carry the page in tabular figures. There are no moustaches, barber poles, gold foil or leather textures.

**Signature move:** the "plate". The primary action and each selectable time slot are rectangular enamel plates: a 2 px ink rim, a 4 px radius, and a yellow fill when they are the primary or the chosen one. Nothing else on the page has a coloured fill.

### 3.2 Palette (8 hex values, 9 roles)

| Token | Hex | Role |
|-------|-----|------|
| `--bg` | `#F0F1EE` | Page ground (cool chalk/tile grey, not cream) |
| `--surface` | `#FBFBF9` | Panels, tables, inputs, sheets |
| `--text` | `#17191A` | Ink: body text, headings, plate rims, focus ring |
| `--muted` | `#5B615E` | Secondary text, meta, input borders (functional lines) |
| `--accent` | `#F2C230` | Signal yellow: primary CTA fill, selected slot, current-day marker. **Never used as text or as a thin line on light grounds.** |
| `--accent-contrast` | `#17191A` | Text and icons on accent (same hex as `--text`) |
| `--border` | `#C8CCC6` | Decorative dividers and table rules only (not a control boundary) |
| `--danger` | `#B3261E` | Errors, cancellations, destructive actions |
| `--success` | `#2E6B45` | Confirmed bookings, positive deltas |

Computed WCAG 2.x contrast ratios (relative luminance formula, script run locally):

| Pair | Ratio | Verdict |
|------|-------|---------|
| text `#17191A` on bg `#F0F1EE` | **15.56:1** | AAA |
| text on surface `#FBFBF9` | 17.03:1 | AAA |
| muted `#5B615E` on bg | 5.59:1 | AA (normal text) |
| muted on surface | 6.11:1 | AA; also ≥3:1 for input borders |
| **accent-contrast `#17191A` on accent `#F2C230`** | **10.53:1** | AAA |
| accent on bg | 1.48:1 | Fails as a boundary, so every yellow plate gets a 2 px ink rim (rim vs bg 15.56:1) |
| danger `#B3261E` on surface / bg | 6.31:1 / 5.77:1 | AA |
| success `#2E6B45` on surface / bg | 6.13:1 / 5.60:1 | AA |
| white on danger / white on success (filled badges) | 6.54:1 / 6.35:1 | AA |
| text on row-hover tint `#E6E8E4` | 14.30:1 | AAA |
| border `#C8CCC6` on surface | 1.57:1 | Decorative only, by design |

Distribution: about 60% bg/surface greys, 30% ink (type, rims, the dark admin sidebar), and under 10% yellow. Yellow appears on at most one or two elements per screen.

### 3.3 Typefaces (Google Fonts, Cyrillic verified)

| Role | Family | Why | Verified |
|------|--------|-----|----------|
| Display (headings, price board, barber names) | **Alumni Sans** (variable 100–900; use 600–800, mostly uppercase) | Condensed grotesque that reads like painted or enamel sign lettering. Fits long Russian words in narrow columns. | `fonts.googleapis.com/css2?family=Alumni+Sans` returns `cyrillic` and `cyrillic-ext` subsets. The TTF has the `tnum` and `pnum` OpenType features. https://fonts.google.com/specimen/Alumni+Sans (200) |
| Body and UI (forms, tables, everything else) | **Golos Text** (400–900; use 400/500/600) | Made for Russian-language interfaces. Neutral but not Inter. | `cyrillic` and `cyrillic-ext` subsets. The TTF has `tnum`. https://fonts.google.com/specimen/Golos+Text (200) |

- Two families only. No third "mono" face. Times and prices use `font-variant-numeric: tabular-nums` in Golos Text (verified `tnum`).
- Fallback alternatives, also checked: Fira Sans Extra Condensed (display) and Onest (body). Both have Cyrillic subsets; Onest has `tnum`.
- Load with `display=swap` and only the weights we use. Set `lang="ru"` and `hyphens: auto` on body text only, never on headings.

**Type scale** (body base 16 px, ratio 1.25; display steps jump harder because condensed type looks small):

| Step | Size / line-height | Face | Use |
|------|--------------------|------|-----|
| `xs` | 12 / 16 | Golos 500, +0.02em, uppercase | Table headers, tags |
| `sm` | 14 / 20 | Golos 400 | Meta, admin body (dense) |
| `base` | 16 / 24 | Golos 400 | Public body, form text |
| `md` | 20 / 28 | Golos 600 | Section titles inside panels, slot times |
| `lg` | 32 / 32 | Alumni 700 uppercase | Step titles («Выберите время») |
| `xl` | 48 / 46 | Alumni 800 uppercase | Page titles, barber names on profile |
| `2xl` | 80 / 72 | Alumni 800 uppercase | One per page at most: the shop name or the hero statement |

Body line length is capped at 68ch. Display letter-spacing is 0 to +0.01em. Never track out lowercase.

### 3.4 Spacing and grid
- Base unit 4 px. Scale: 4, 8, 12, 16, 24, 32, 48, 64, 96. Tight inside a group (8–12), generous between sections (64–96 on public pages, 24–32 in the admin).
- Public site: 12-column grid, max content width 1200 px, 24 px gutters (16 px under 640 px), 16 px side margins on mobile. Layout is asymmetric, not a centred column: the booking flow takes 8 columns and a sticky summary takes 4.
- Admin: full-width fluid. 232 px fixed sidebar in ink with surface-coloured text. Content in a 12-column grid with 16 px gutters and no max width (tables need the room).
- Breakpoints: 360 (minimum designed width), 640, 960, 1280, 1600 (admin only).
- Touch targets: at least 44 px on public pages, at least 32 px rows in the admin with a full-row click area.

### 3.5 Radii and elevation
- Two radii only: **4 px** for plates, inputs, buttons and photos, and **0** for tables, page sections and the admin sidebar. No pills and no circles. Barber photos are square, cropped at shoulder height.
- Elevation through ground change (bg → surface) and a 1 px ink or muted line. One shadow exists, only on floating layers (popover, mobile bottom sheet): `0 8px 24px rgb(23 25 26 / .16)`, and never combined with a hairline border.

### 3.6 Motion
- Durations: 120 ms (state change), 180 ms (step change, popover), 240 ms (bottom sheet). Easing `cubic-bezier(.2, 0, 0, 1)` (ease-out). No bounce, no spring overshoot.
- Animate only `opacity` and `transform`. Step change: fade plus 8 px horizontal shift, in the direction of travel. Slot selection: colour swap only, no scale.
- Nothing animates on scroll. No skeleton shimmer. Use a static «Загружаем расписание…» line with a progress bar only if loading takes over 400 ms.
- `prefers-reduced-motion: reduce` makes every transition 0 ms. Content is never hidden waiting for an animation.

### 3.7 Booking flow (public site)

The entry is a three-option segmented control at the top of `/book`, like the YCLIENTS start menu but with our own wording. The selected service persists across modes.

1. **«К своему мастеру»: a specific barber at a time.** Barber (square photo, name in Alumni, level tag "мастер / старший / арт-директор", next free slot shown on the card), then the service list (price for *this* barber's level, duration), then a 14-day day strip, then a time grid. Deep link `/barber/<slug>` opens this mode with the barber preselected.
2. **«Любой мастер»: any free barber at a chosen time.** Service, then day, then a time grid built from the union of all barbers' free slots. Each slot shows a small count «свободно 2». After a time is picked, a short list of the barbers free at that time appears, preselected with "любой" (assignment rule: the barber with the most free time that day, as Fresha documents). A price range is shown if levels differ («2 500–4 000 ₽»), then the exact price once someone is assigned.
3. **«Ближайшее окно»: any free slot in a range.** Service, then a range: day chips (сегодня / завтра / выходные / свой диапазон) plus a time-of-day window (утро 10–13, день 13–17, вечер 17–22, or custom). The result is a chronological list grouped by day. Each row reads `сб, 13 дек · 11:30 · Артём (старший) · 3 500 ₽`, and the first row is marked «ближайшее». Empty state: «В этом диапазоне окон нет», with one button that widens the range by a day.

Shared rules:
- A **sticky summary** (right column on desktop, bottom bar on mobile) shows service, barber, date and time, duration and total, and holds the single yellow «Записаться» plate. It is the only yellow element until a slot is selected.
- Time grid: 24-hour format, 15-minute or service-duration steps, 4 columns on mobile and 6–8 on desktop. Busy slots are not rendered (no grey disabled sea), except for one muted line «до 12:00 всё занято». Past times today are hidden.
- Russian formatting: dates «пт, 12 дек», durations «45 мин» / «1 ч 15 мин», prices with a narrow no-break space as the thousands separator and a trailing ₽ («2 500 ₽»), variable prices «от 2 000 ₽».
- Confirmation form: name plus phone (`+7` mask, `inputmode="tel"`), optional comment, visible labels, errors under the field. No account and no password. The cancellation policy is one sentence above the button.
- Success screen: a big Alumni time («СБ 13 ДЕК, 11:30»), the barber, the address with metro, and "Add to calendar (.ics)" and "Cancel" actions. No confetti, no emoji, no "Your booking is confirmed! 🎉".

### 3.8 Admin panel
- Navigation: ink sidebar with five items (Журнал, Мастера, Услуги и цены, Статистика, Настройки) as text labels. If there are icons, they come from one outline set (e.g. Lucide or Phosphor at 1.5 px stroke).
- **Журнал (schedule):** barbers as columns, time as rows in 15-minute increments. A booking is a block with a surface fill and a 2 px left edge in ink (confirmed) or danger (cancelled, with strikethrough plus the text label «отменено», so it is never colour alone). The current time is a 2 px yellow line with an ink time label.
- **Tables:** 36 px rows (32 px in compact mode), 1 px `--border` rules, no zebra stripes, hover tint `#E6E8E4`. Headers are `xs` uppercase. Text columns left-aligned, numbers right-aligned with `tabular-nums`. The ₽ sign goes in the column header, not repeated in every cell. Sticky header and first column.
- **Услуги и цены:** a matrix with services as rows and barber levels (мастер / старший / арт-директор) as columns, edited inline in the cell. Duration is its own column. This replaces CHOP X CHOP's slash string.
- **Statistics:** one primary figure per view (e.g. revenue for the week, in Alumni at 48 px), with 3–4 secondary figures at 20 px in a single row. No row of equal KPI cards. Charts: ink bars, the current period in yellow with an ink outline, direct labels instead of legends, and no gradients or area fills.
- **Settings** exposes minimum notice and booking window (Fresha-style), slot step, and the "any barber" assignment rule.
- Empty, loading and error states are designed for every table: «Записей на этот день нет», with an action.

### 3.9 Don't list
- No purple, violet, indigo or blue-to-purple gradients. No gradients at all, including on text.
- No Inter, Roboto, Poppins, Montserrat, Open Sans or Lato. No third font family. No italic serif "accent word" in headlines.
- No cream/beige/parchment ground, no leather, wood or paper textures, no gold foil, no black-and-gold "premium" scheme.
- No barbershop clip-art: poles, moustaches, scissors, razors as decoration, vintage badges or "Est. 2014" crests.
- No glassmorphism, `backdrop-filter`, blurred blobs, glow shadows or grid-line backgrounds.
- No emoji in UI copy, buttons, headings or as icons.
- No centred hero with three feature cards. No icon-tile-above-heading cards, no testimonial carousel, no logo wall.
- No radius above 4 px, no pills, no `rounded-2xl` cards, no cards inside cards, no coloured side-tab borders on cards.
- No eyebrow chips, no "01 / 02 / 03" section numbering, no pulsing "live" dots, no invented stats or reviews.
- No scroll-triggered fade-ins, parallax, bounce or spring easing, or skeleton shimmer.
- No yellow text or thin yellow lines on light grounds (1.48:1). Yellow is only ever a fill under ink.
- No placeholder-as-label, no colour-only status, no centred numeric columns, no proportional figures in tables or time grids.
- No marketing filler («Откройте для себя…», «Премиальный сервис нового уровня»). Copy names things: «Стрижка машинкой, 30 мин, 1 800 ₽».
