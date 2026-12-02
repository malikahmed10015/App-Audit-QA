---
name: app-audit-qa
description: Release-ready audit, QA and fix loop for any Android app (any niche; Kotlin/Compose source, APK) or HTML app prototype, run the way a QA firm would before launch. Use when the user says "audit the app", "QA test", "test all scenarios", "find friction/dead ends", "crash/ANR free", "UX/UI review and fix", "make it ready to publish" or "app audit".
---

# App Audit & QA: make the app ready to publish

**Goal**: when this skill finishes, the app is **ready to publish on Google Play**, with at most minor, listed tweaks left. It tests the app the way a QA firm and a beta group would. It reviews it as a senior UX/UI designer would, fixes what it finds, re-tests until a full pass is clean, checks the Play release rules, then cleans up after asking.

It works for **any niche** (finance, cleaner, camera/editor, prank, wallpaper, lock/vault, fitness, education/kids, tools, GPS, AI, social/downloader…) and for projects **with or without** a PROGRESS.md/PRD.

The user is usually in a hurry: run the passes in **parallel agents**, then merge, fix and re-test.

## Safety rules (read first, they beat every other section)

The skill must **save the user work, never create work**. It fixes problems **inside** the existing app flow on its own. Anything that changes the flow or removes something is only **suggested**, and done only after the user confirms.

### ✅ Auto-fix: allowed without asking
- **Code**: crashes, ANRs, freezes/jank, main-thread work, memory leaks, lifecycle/process-death bugs, unhandled errors, missing null/empty/bounds checks, release-only (R8) crashes, and technical policy fixes that don't change what the user sees or does (exported flags, PendingIntent flags, FGS types)
- **UI**: typos and grammar, alignment, spacing/padding to the app's own tokens, clipped or overflowing text, contrast (same colour, lighter or darker shade), touch targets (bigger hit area, same look), icon sizes, corner radius and font size made consistent with the app's tokens, edge-to-edge insets, dark-mode colours, missing contentDescription
- **Broken states on existing screens**: an empty/error/loading state that shows blank, wrong or forever
- **A way out of a dead end**: a back/close that returns to the *previous* screen (no new destination)

### 🧹 Dead-code cleanup: allowed, but only with proof
Leftovers the app no longer uses may be deleted without asking: unused screens/composables/activities/fragments and their ViewModels, unused classes and functions, unused resources (drawables, layouts, strings in **every** locale, colours, dimens, raw/fonts/animations), and unused libraries.

**Find them with tools, not guesses:**
- Resources: `./gradlew lintRelease` (`UnusedResources`, `UnusedIds`)
- Code: R8 usage report (add `-printusage build/outputs/usage.txt` to the release ProGuard rules for one run), detekt `UnusedPrivateMember`/`UnusedPrivateClass` if present, plus a grep of the name across the whole project
- Screens: not a destination in the nav graph and not referenced by any route, intent, deep link or manifest entry
- Libraries: the dependency-analysis Gradle plugin (`./gradlew buildHealth`), or no import of the library's package anywhere

**Delete only when all of these are true; otherwise it goes to Suggestions:**
- No reference anywhere: Kotlin/Java, XML, the manifest, nav graphs, Gradle, `build.gradle` resValues, tests, `assets/`/JSON/config files, ProGuard keep rules
- Not loaded by name at runtime: no `getIdentifier(`, `Class.forName`, reflection, serialization, WorkManager/Koin/Hilt by class name, a `@Keep` annotation, or a name sent from a server/remote config (Firebase Remote Config, theme/content APIs). Images or sounds a server or JSON can ask for stay
- Not in progress: the file wasn't created or edited in the last 30 days (`git log -1 --format=%cr -- <file>`); recent work may be unfinished on purpose
- Not behind a feature flag, A/B test, build flavor or `src/debug`, and not marked `audit:keep`
- Not part of something still shipped in another flavor or module

**How to delete safely:**
- One separate commit, `chore(audit): remove unused code/resources`, so it can be undone with a single `git revert`
- After deleting: the debug **and** release builds, lint, unit/UI tests, and a smoke run of every journey. If anything fails, restore it and move that item to Suggestions
- In the report, list every removed item (file, why it's unused, what proved it) and the APK/AAB size before → after

### ⛔ Never without the user's OK: suggest only
- **App flow**: navigation, screen order, adding/removing/merging screens, tabs or steps, buttons that go somewhere new, onboarding, where the user lands after an action
- **Deleting anything that is used, or might be used**: live screens and features, user data, tests, and any unused-looking item that fails a Dead-code cleanup check (loaded by name, recent work, behind a flag, `audit:keep`)
- **Business choices**: ad placement/frequency, paywall timing/content, prices, product IDs, free vs premium limits, analytics events, which permissions are asked
- **Brand and copy**: wording beyond typos, names, tone, brand colours, fonts, and the design tokens themselves
- **Risky upgrades**: targetSdk, Billing, AGP/Compose majors, DB schema, signing, package name, versionCode, keystore, flavors, CI
- **Structure**: architecture rewrites, moving/renaming files, reformatting whole files
These go to **Suggestions awaiting approval** in the report (what, where, why, effort, mockup). Apply one only after the user confirms it, then re-test.

### Intentional choices stay
Before fixing anything, check whether it's on purpose. Leave it, and report it only if it really hurts users, when it is:
- marked `audit:keep`, `@Suppress`, `tools:ignore`, or in the lint baseline
- explained in a comment, commit message, PRD, design or `.audit/decisions.md`
- repeated the same way across the app (a pattern is a decision)
- part of the niche's effect (a prank screen meant to look broken, a fake-call UI, retro style, decorative low-contrast art), debug-only code, or behind a feature flag
When unsure, don't change it. Put it in the approval list.

### Undo is always one step away
- Before the first change: create branch `audit/<date>` and tag `audit-baseline-<date>` from the current state (not a git repo → make a zip backup of the project and say where it is). Never work on main, never push, never `reset --hard`, `clean -fd`, `push --force` or rewrite history.
- Leave the user's uncommitted changes untouched. If a fix would collide with them, skip that fix and put it in the end list.
- One small commit per fix group, with the smallest diff that works in the existing code style. No drive-by refactors.
- After each group, build + tests. If something that worked before breaks, revert that commit automatically and report it.
- A fix needing more than ~10 files or ~300 lines, or touching a protected area → don't apply it; put it in the end list with the planned change, and carry on with the rest.
- After every commit group run `python3 audit_guard.py audit-baseline-<date>`. It **fails** on deletions outside the cleanup commit, work outside the audit branch, and changes to signing/keystore/google-services files. It lists **needs approval** for applicationId/version/SDK, billing, permission and navigation changes. On a failure, revert that commit. On needs approval, revert it and move it to Suggestions unless the user already approved it.

### Device and data safety
A real phone or an emulator both work. Real phone: consent comes from the start card (Intake step 4), then `ALLOW_REAL_DEVICE=1`. On a real phone the script sends no Home/volume/power/app-switch events in monkey, keeps the screen awake, skips the fake phone call, and restores every setting including the phone's own screen size and density, even if interrupted. The upgrade test uninstalls the app, so it runs only with `ALLOW_UNINSTALL=1`. Never `pm clear`, uninstall or wipe data of an app the user uses for real without asking. A spare/test phone or a test account is best. Never click real ads or make real purchases.

### Less work for the user: no interruptions
**Ask at the start, ask at the end, never in between.** After the start card, run every step to the end without stopping for input, even in Full mode with many rounds. Anything that would need the user mid-run (approval, a conflict, a big fix, a missing device or file, a guard "needs approval") is **not** asked then. Skip it safely, keep working, and add it to the end list. Auto-fixes need no questions. Every approval item goes into **one list at the end** (AskUserQuestion multi-select, grouped: flow changes, removals, business, copy/brand, upgrades). Save the answers to `.audit/decisions.md` (approved / rejected / keep as is) so the next audit never raises them again.

## Run modes (save time and usage)

Pick the mode from the user's words and say it in one line, without asking:
- **Quick** (default for "test / check / audit the app", ~20–40 min): static scan (P0–P2, baseline), lint + unit tests, the prototype crawl or the core journey on the phone, the screen matrix (small + tablet + landscape), dark mode + font 200%, one monkey run (1 seed × 1,500), release-gate scan. 2 agents. Fix P0/P1 + clear UI mistakes. At most 2 fix rounds. Short report.
- **Full** ("ready to publish", "release", "full audit", "everything"): every section of this skill, all agents, all 4 screen sizes + landscape, 3 seeds × 5,000, up to 6 fix rounds.
If Quick finds no P0/P1, stop there and offer Full in one line.

**Usage rules (both modes)**
- Scripts first, judgment second: read the scripts' summaries, not raw output. Never paste a whole logcat, lint XML, UI dump or file listing into context; grep for the lines needed.
- Look at screenshots only for screens with a finding, or for design comparison. Images are the most expensive input, so check sizes with `ui_dump_check.py` numbers first.
- Each agent gets only its slice (its packs + the screens it owns) and returns at most ~40 finding lines. No agent re-reads the whole codebase.
- Targeted regression: after a fix, re-test only the checks and screens the change touches. Run one full pass at the very end.
- The first run writes `.audit/scan-baseline.json` and `.audit/decisions.md`. Later runs report only new issues and reuse Maestro flows and screenshot baselines.

## 0. Intake (2 minutes, no questions if avoidable)

1. Identify the app and its input. Read the memory `/areas/<app>.md` file if one exists.
2. Classify the input. Each type has its own test engine:
   | Input | Engine |
   |---|---|
   | HTML prototype (Claude Design export, `index.html`, zip) | `crawl_prototype.py` (Playwright). Fixes go into a copy |
   | Android source (Gradle project / zip / repo on disk) | `android_static_scan.py`, `./gradlew lint test assembleRelease`, Roborazzi screenshot tests (JVM, no device), and, with a device/emulator, Maestro journeys, `adb_stress.sh`, `ui_dump_check.py`, UI tests |
   | APK/AAB only | device engines + `apktool d` for the manifest scan. Report what couldn't be tested |
   | Screenshots / Figma | design + friction passes only. Say so |
3. Check the environment **before asking anything**: `adb devices` (real phone or running emulator?), `emulator -list-avds` (emulators that can be started), `/dev/kvm`, Android SDK, network, and an older release APK for the upgrade test.
4. **Ask everything once, in a single start card** (one AskUserQuestion call, only the questions that apply), then never stop again until the end:
   - **Device**:
     - Real phone connected: "Test on your connected phone? Settings change during the test and are restored after; the test app's data may be reset." → run with `ALLOW_REAL_DEVICE=1`.
     - Emulator already running: use it, no question.
     - Nothing connected: "No phone is connected. Connect your phone now, or should I use the emulator `<avd>`?" Options: *I'll connect my phone* (then `adb wait-for-device`, up to 10 min) · *Use the emulator* (`emulator -avd <avd> -no-snapshot-save &`, then wait until `getprop sys.boot_completed` is 1) · *Skip phone tests* (static + build + JVM screenshot tests only).
   - **Upgrade test** (only if an older APK exists): "Allow the update test? It uninstalls the app on the device, which wipes the test app's data." → `ALLOW_UNINSTALL=1`.
   - **App/input** (only if unknown or nothing attached).
   With no answer (unattended run), the defaults are: a running emulator if one exists, else start the first AVD, else skip phone tests; no upgrade test. Say which default was used at the top of the report.
5. A device that disconnects mid-run is never a reason to stop and ask. Retry `adb wait-for-device` for 2 minutes, then finish everything else, mark the phone checks **NOT RUN**, and list "reconnect the phone and re-run the phone pass" at the end.
6. Create a task list: Contract → Niche & capabilities → Inventory → Parallel audit → Triage → Fix → Regression loop → Release gate → Report → Cleanup.

## 1. Contract: what "correct" means for THIS app (works with no docs)

Build `contract.md` from whatever exists, in this priority order (higher wins when sources disagree):
1. Rules the user gave in this request (tokens like 16dp padding, corners 6/4/12dp, must-have flows)
2. `PROGRESS.md`, PRD, README, `docs/`, the memory area file
3. Design reference: `docs/design/screens/`, Figma, HTML prototype
4. **The code itself** (always available): nav graph/routes, screens, `strings.xml` (feature names, button labels), manifest (permissions, services, receivers, widgets, deep links), dependencies (ads, billing, Firebase, maps, camera, ML), settings screens, DB entities (what data the app keeps)
5. The live Play listing if the app is published (promised features, recent reviews = known complaints), and the top 3 competitors in its niche (what users expect)

Contract content:
- **App niche, core job** (the one thing users come for) and **target users**
- **Feature list**: each tagged by source `[doc] [code] [design] [listing] [inferred]`
- **Design tokens**: from theme files (`Color.kt`, `Type.kt`, dimens, shapes). With no design system, use the project's most frequent values plus Material 3 defaults (4/8dp grid, 48dp targets, M3 type scale) and say so
- **Done criteria** (section 8) + any the user added
- **Test assets**: existing unit/UI tests, Maestro flows, screenshot tests, CI config. Reuse them and add what's missing
With no docs, don't stop and don't ask. Infer the contract and mark it `[inferred]`. When two sources conflict (for example, code and design disagree on a flow), follow the priority order above, keep the current behaviour, and put the conflict in the end list.

## 2. Detect niche + capabilities, then pick test packs

Detect from the contract, manifest and dependencies, and run **every pack that applies**. Each becomes scenario rows with exact steps, input, expected and actual.

### Universal packs (every app)
- **Text input**: empty, whitespace only, 500+ chars, emoji, RTL/Urdu/Arabic, newlines, leading/trailing spaces, special chars, paste, duplicates, rapid double-tap on submit
- **Data volume**: 0 / 1 / many / 1,000+ / 10,000 items (seeder or fixture); check scroll jank, search speed, charts, export size, startup time
- **Dates/time** (if the app shows or stores dates): month end, Feb 29 and 2100 non-leap, year boundary, recurring items on 29–31, DST, timezone change, 12/24h, week start Sun/Mon, clock moved backward
- **Destructive actions**: every delete has confirm or Undo (Snackbar undo for single items, confirm for bulk); "delete all data"/reset really wipes DB, prefs, files, widgets and scheduled work, and the app starts clean after
- **Lifecycle & navigation**: rotation, theme switch with a screen open, font 200%, split-screen, background → return, process death, Don't-keep-activities; system back from every screen, back from notification/deep-link entry, back during loading, double navigation; no dead ends, no back traps
- **State persistence**: settings and in-progress work survive restart; first-run vs returning behaviour is correct (onboarding not shown again)

### Niche packs
- **Finance / expense / budget / invoices**: 0, 0.01, 999,999,999.99, negative, decimals; "2,400.50" vs "2.400,50" under en-US/de-DE/fr-FR/ur/ar locales; every currency incl. 0-decimal (JPY) and 3-decimal (KWD); totals = sum of rows (BigDecimal/minor units); month end, Feb 29, recurring on 29–31; transfers between accounts balance; export CSV/PDF; delete + undo
- **Cleaner / storage / battery / booster / device info / permission & notification managers**: results are real, not fake numbers (Play misleading-claims policy); never delete user files without a preview and confirm; huge storage scans run off the main thread with progress and cancel; all-files/usage-access/accessibility/notification-listener grant + deny flows with prominent disclosure; OEM quirks (Xiaomi/Samsung autostart, battery optimisation)
- **Camera / photo / video editor / filters / blur / AI photo / collage / reverse video**: camera denied, in use by another app, or missing; front/back/flash/rotation; huge images (50MP, HEIC, PNG with alpha, corrupt), long 4K videos; editor undo/redo, process death mid-edit (no lost work), cancel export; export quality/size, saves to gallery via MediaStore, share; memory (OOM) on low-end devices
- **Audio / music / voice changer / prank sounds / ringtone / instruments / tuner / recorder / DJ**: mic denied; audio focus (call, another app plays), headphones/Bluetooth connect/disconnect, silent mode / volume 0; background playback + media notification; latency; long recordings, storage full; "set as ringtone" (WRITE_SETTINGS) flow
- **Wallpaper / themes / keyboard / widgets / lock screen / battery & volume styles / overlays**: apply to home/lock/both on several aspect ratios; overlay & accessibility-service enable flows, disable from Settings while running; reboot persistence; IME enable/switch, password fields; live-wallpaper battery; OEM launcher differences
- **Lock / vault / app lock / anti-theft**: PIN/pattern/biometric, wrong attempts + lockout, forgotten-PIN recovery, biometric changed/not enrolled; bypass attempts (recents, split screen, notification shade, quick settings, safe mode, uninstall); hidden files survive app update; FLAG_SECURE; intruder-photo permission
- **Prank / fun / entertainment**: fun within 2 taps; every fake screen (broken screen, fake call) has an obvious, reliable exit (back, gesture, tap pattern); disclaimers; content safety; ad frequency doesn't kill the joke
- **Health / fitness / steps / sleep / water / nutrition / habit / quit trackers**: sensor missing, activity-recognition/Health Connect permissions; units (kg/lb, km/mi, kcal/kJ); day reset at midnight and on timezone change; streak logic across missed days; reminders; medical disclaimer
- **Education / language / kids / stories / colouring**: kids → **Families policy** (certified ad SDKs only, no personal data, parental gate before purchases/links/settings); progress saved; offline content; read-aloud/TTS; age-appropriate copy
- **Productivity / notes / todo / reminders / alarm / calendar / habit**: alarms fire on time in Doze, after reboot, in DND, after time change; snooze and recurring rules; autosave (never lose text); search; sync conflicts
- **Tools / calculators / converters / scanners / flashlight / compass / metal detector / speaker cleaner / QR**: correctness against reference values (precision, divide by zero, huge numbers, rounding, unit tables); sensor absent; honest claims; works offline
- **Maps / GPS / location / family locator / flight tracker**: precise vs approximate, background location with prominent disclosure + Play declaration; GPS off, no fix, mock location; offline map; battery drain; API-key quota errors
- **Social / content / downloader / stickers / wishes & quotes / short video / invitations**: IP/copyright policy (downloading from YouTube etc. is a Play rejection risk); share to an app that isn't installed; pagination, caching, offline; UGC needs report/block; WhatsApp sticker rules (3–30 per pack, sizes, tray icon)
- **AI apps (chat, generation, detection)**: timeouts, rate limits, offline, slow responses with progress + cancel; Play AI-content policy (in-app report/flag for generated content); harmful-output handling; model download size; cost guard
- **Backend / account apps**: sign up / in / out, forgot password, token expiry, multi-device, roles, 4xx/5xx/maintenance; **account deletion in-app and on the web** (Play requirement)
- Niche not listed: write its pack first (what can go wrong for the core job, its data, its permissions, and what competitors' 1-star reviews complain about), then test it.

### Capability packs (auto-triggered)
- **Ads**: test ids in debug only; no-fill/failed load leaves the app fully usable; no ads covering content or placed near buttons (accidental clicks); interstitial frequency; app-open ad behaviour; **UMP consent** form for EEA/UK; premium removes ads
- **Billing / subscriptions**: license-tester purchases: buy, cancel, pending, decline, refund, restore, reinstall, other device; acknowledge purchases; upgrade/downgrade/grace period; paywall has a visible close; localised prices; premium survives restart
- **Runtime permissions** (each): allow, deny, "don't ask again" → settings deep link, revoke while open, Android 14 partial photo access; rationale shown before the system dialog
- **Notifications / background**: POST_NOTIFICATIONS, channels, tap opens the right screen with a sane back stack; WorkManager, FGS types, exact alarms, BOOT_COMPLETED, Doze
- **Network**: offline at launch / mid-action, slow 2G, timeouts, retry, cached content
- **Storage / files / export / import / share**: photo picker, scoped storage, SAF cancel, file exists, corrupt import, huge export, round-trip restore
- **Widgets, deep links, share-in, IME, accessibility service, overlay, in-app update/review, Firebase/analytics consent, localisation/RTL**: each gets its standard rows

## 3. Inventory

`inventory.md`: every screen and state (empty, loading, error, offline, permission-denied, premium-locked, first-run vs returning, 0/1/many/10,000 items), every journey (core job first), every entry point (launcher, notification, widget, deep link, share, recents, process-death restore). For prototypes, run the crawler first (`--no-variants`); `states.json` is the graph.

## 4. QA-firm test plan (every level, with a gate)

| Level | What | Tool | Gate |
|---|---|---|---|
| Static | lint, risk scan, dependency/policy scan | `./gradlew lint`, `android_static_scan.py` | no errors; every P0/P1 hit confirmed or dismissed |
| Unit | ViewModels, use cases, calculators, formatters, date logic, parsers | JUnit/Turbine | pass; add tests for every bug fixed |
| Integration | DB (Room) incl. **migrations from every past schema**, repositories, DataStore | Robolectric/instrumented | pass |
| UI / instrumented | each journey's happy path + key errors, with accessibility checks | Compose UI test / Espresso | pass, 0 a11y failures |
| Screenshot | every screen × Light/Dark × accent × font 1.0/2.0 | Roborazzi/Paparazzi | matches design, then becomes the regression baseline |
| E2E journeys | every journey on a device, first-time + daily user | Maestro | all pass |
| Smoke / sanity | install → launch → core job → kill → relaunch | Maestro | pass on every build |
| Exploratory | timed sessions per persona (step 5, Agent A) | human-like walkthrough | findings logged |
| Monkey / fuzz | ≥ 3 seeds × ≥ 5,000 events, debug (StrictMode) + release (R8) | `adb_stress.sh` | 0 crashes, 0 ANRs |
| Screen sizes & compatibility | **screen matrix on the connected phone**: small (360×640dp), normal, large, tablet (800×1280dp), landscape. Each gets a screenshot, a UI dump checked by `ui_dump_check.py`, a short monkey and the Maestro journey (`MAESTRO_FLOW`). Plus minSdk/latest-API emulators when available | `adb_stress.sh` (3b) + `ui_dump_check.py out/ui/*.xml` | no crash; no clipping, overlap or content under the bars; targets ≥ 48dp on every size |
| Performance | cold start, jank, memory, APK/AAB size, battery/wakelocks | `am start -W`, `gfxinfo`, `meminfo`, Macrobenchmark if present | cold start < ~1.5 s mid-range; janky frames < 5%; no leaks |
| Accessibility | contrast, 48dp targets, labels, TalkBack order, font 200%, display size max | UI tests + `ui_dump_check.py` + TalkBack pass | 0 failures |
| Localization | every shipped language, long German strings, RTL, locale number/date formats | per-app locale | no clipping, correct formats |
| Security / privacy | exported components, cleartext, keys in code, PII in logs, backup rules, FLAG_SECURE where needed, data actually deleted | static scan + manual | 0 P0/P1 |
| Install / upgrade | fresh install, **upgrade from the last released build with data**, uninstall/reinstall, clear data, Google backup restore | `OLD_APK=… adb_stress.sh` | no data loss, no crash |
| Interruptions | incoming call, alarm, battery saver/low battery, screen off mid-flow, Doze, DND, headphones, multi-window, app switch mid-purchase | `adb_stress.sh` + manual | state kept, no crash |
| Regression | everything above re-run after every fix round | all | step 7 |
| Release candidate | final **signed release AAB/APK** through smoke + monkey + journeys | all | pass |

## 5. Parallel audit (launch all agents in ONE message)

Quick mode: 2 agents only (UX = A+B+C, QA = D+E+F). Full mode: all agents below.

Spawn with the Agent tool (`general-purpose`, background). Give each `contract.md`, `inventory.md`, the chosen packs, the input path and its output file. Findings are JSON lines `{id, pass, sev, screen, title, steps, expected, actual, evidence, why_it_matters, fix}`, and each hit must be **opened and confirmed**.

- **A. Beta / UAT users (exploratory).** Simulate a closed-beta group, one session each, as personas: (1) first-time impatient user, (2) daily power user with lots of data, (3) older/low-vision user (font 200%, TalkBack), (4) low-end phone user (2–3 GB RAM, minSdk, slow storage), (5) non-English/RTL user, (6) offline/poor-network user, (7) privacy skeptic who denies every permission, (8) random tapper. For each: tasks attempted, taps per task, confusion, dead ends, unclear text, waits without feedback, forced steps (paywall/permission/ads before value), lost work, missing undo/confirm, dark patterns, trust breakers. Each persona gives a 1–5 star rating and writes the **Play review they would leave**. Collect the predicted 1–2★ reviews: those are the launch risks. Script the journeys as Maestro flows with a screenshot per step so they re-run every round.
- **B. Senior UX/UI designer.** Check against the contract tokens first, and generic defaults only where none exist:
  - Hierarchy: one primary action per screen, clear H1 → body → caption, nothing competes with the CTA
  - Spacing & alignment: 4/8dp grid, consistent screen padding (16/20/24dp), card padding and gaps, vertical rhythm, aligned edges
  - Typography: ≤ 5–6 sizes in one scale, consistent weights, line-height 1.3–1.5, no text < 11sp
  - Colour & contrast: WCAG AA (4.5:1 body, 3:1 large text and control icons/borders) in Light, Dark and **every accent/theme option**; semantic colours (error/success/warning) used consistently
  - Components: consistent buttons/cards/chips/corners/elevation, one icon style and size set, pressed/disabled/selected/focused states
  - Touch targets ≥ 48dp, thumb reach for primary actions, edge-to-edge insets (status/nav bar, gesture nav)
  - Empty / loading / error / offline states designed (no blank screens, no endless spinners)
  - Copy: clear verbs on buttons, consistent naming, no truncation, room for +30% translation length
  - Product: **missing features** the niche expects (compare the top 3 competitors), **things to remove or simplify** (low value, duplicate, clutter), **additions** with value × effort
  Evidence: crawler / `ui_dump_check.py` / a11y-check output, screenshots.
- **C. Visual QA vs design.** Every screen and state in Light/Dark (and each accent) next to the design reference, plus a diff image. Every mismatch in spacing, size, colour, radius, icon, copy, or a missing/extra element: screen | element | design | build | fix. With no design reference, check consistency against the contract tokens and the app's own best screen.
- **D. QA scenarios.** Execute the scenario matrix (inventory × section 2 packs × section 4 levels that need no device or have one): every button at least once, inputs (empty, 500 chars, emoji, RTL, paste, double-tap submit), data volumes, network, permissions, lifecycle (rotation, theme switch with a screen open, font 200%, process death, Don't-keep-activities), back from every screen, monetization. Result per row: PASS / FAIL / NOT RUN (+ reason).
- **E. Stability & performance.**
  - `android_static_scan.py`, then open every P0/P1 hit and confirm or dismiss it with a reason
  - Read the code for: work on the main thread (DB, files, bitmaps, network, package listing, big JSON parsing), `runBlocking`, receivers doing work, FGS start rules (API 31/34), exact alarms, PendingIntent flags, notification permission, exported components, R8 keep rules for reflection/serialization (crashes only in release), nullable intent extras, process-death restore (SavedStateHandle), coroutine exceptions without handlers, `!!`, empty-list `first()`, number parsing of user input
  - `./gradlew lintDebug testDebugUnitTest assembleRelease`, then read the lint results for `NewApi`, `MissingPermission`, `UnspecifiedRegisterReceiverFlag`, `ExportedReceiver` etc.
  - StrictMode in debug (zero violations), `connectedDebugAndroidTest` with accessibility checks, `adb_stress.sh` (monkey, config, screen sizes, interruptions, upgrade) on debug **and** release/R8 builds, plus performance numbers
  - Prototypes: every JS exception/console error is a crash
- **F. Release & policy readiness.** Run the section 8 release-gate checks early so blockers surface while there's still time to fix them.
- **G. Navigation map (big apps).** Unreachable screens, no-exit screens, back traps, back that exits from a deep screen, duplicate screens, onboarding shown again, broken deep links.

While agents run, the main agent walks the core journey itself, so the merge has judgment and isn't just a list.

## 6. Triage → fix

- **P0 blocker**: crash, ANR, data loss, dead end / back trap, core job impossible, Play policy/release blocker
- **P1 major**: core-flow friction, dead clicks, missing feedback/undo, contrast < 3:1, overlap/overflow, broken empty/error/offline state, ads/paywall hurting the core job, predicted 1★ review cause
- **P2 polish**: spacing/typography/consistency, contrast 3–4.5, targets 40–47dp, copy
- **P3 nice**: suggestions
Dedupe by root cause. Every finding needs evidence. Drop anything unconfirmed.

Fix P0 → P1 → P2 → polish, applying **only Auto-fix items** (Safety rules); everything else becomes a suggestion:
- **Prototype**: fix a copy (`<name>-fixed.html`): align spacing/type/colours to the existing tokens (AA pairs, light + dark), back/close on dead ends (to the previous screen only), repair broken states, 48px targets, typos. A dead click is wired only where the design/contract shows its destination; otherwise it's a suggestion. A repair, not a redesign.
- **Android source in chat**: don't re-send full files. Give one paste-ready **coding-agent prompt** grouped by priority (file:line, problem, fix, acceptance check), plus a patch if you edited a copy.
- **Repo on disk (Claude Code)**: apply fixes in small commits per group, following `/topics/android-conventions.md`. Add a regression test for every bug fixed.
- Never remove a feature silently. Removals are proposals in the report.

## 7. Regression loop

After each fix round, re-run only the checks and screens the change touches (targeted regression), and run `audit_guard.py`. Run every engine once more as the final full pass, comparing before vs after per rule. **Repeat audit → fix → re-test until a full pass finds nothing new at P0–P2** (cap: Quick 2 rounds, Full 6). Leftovers and anything needing a product decision go to Open decisions. Never call the work done with a known P0/P1.

## 8. Release gate (Google Play) and Definition of DONE

Play rules change every year: **re-check the current requirements with a web search before signing off**. As of late 2026:
- **targetSdk 36** (required for new apps and updates since Aug 31 2026) and a sensible minSdk
- **16 KB page-size support** if there's any native code or native SDK (`zipalign -c -P 16 -v 4`, 16 KB emulator)
- **Play Billing Library 8+** if the app has purchases
- Signed **AAB**, versionCode/versionName bumped, R8 release build tested, mapping file uploaded (Crashlytics/Play)
- No `debuggable`, no test ad ids in release, no debug seeders, logs clean of personal data
- **Data safety form** matches the real SDKs and permissions; **privacy policy** linked in-app and in the listing; sensitive permissions declared with in-app prominent disclosure (all files, accessibility, background location, SMS/call log, overlay, query all packages, exact alarm)
- Account apps: in-app + web **account deletion**. Kids/mixed audience: **Families policy**. Ads: **UMP consent**. AI content: report/flag. Downloaders/IP: content policy
- Content rating questionnaire answers prepared; store listing assets ready (use the `ss-flow` skill for screenshots, icon and feature graphic)
- Upload to **internal testing** and read the **Pre-launch report** (robo crashes, a11y, security); keep crash and ANR rates well under Play's bad-behaviour thresholds (~1.09% user-perceived crashes, ~0.47% ANRs)
- New **personal** developer account (created after Nov 13 2023): plan the **closed test with ≥ 12 testers opted in for 14 continuous days** before production access
- Crash reporting wired, plus in-app review prompt timing (after success, never on first launch)

**DONE only when all are true, with evidence**: every contract journey walked and every screen matches the design (or the tokens) in Light and Dark; build (debug + release), lint, unit, UI and screenshot tests pass; zero crashes/ANRs in monkey and all scenario rows; zero StrictMode violations; zero contrast/spacing/touch-target failures; no dead ends or back traps; every destructive action has confirm or Undo; no flow change or deletion applied without approval; release gate green; report complete. Anything not runnable here is **"not met: needs a device run"**, never "passed".

Final verdict in the report and the summary: **READY TO PUBLISH** / **READY AFTER MINOR CHANGES** (listed, each < 1 hour) / **NOT READY** (blockers listed).

## 9. Report

In a repo → `docs/AUDIT-REPORT.md` with screenshots in `docs/audit/`; in chat → a Docs artifact. Sections:
- Verdict + health score (100 − 15/P0 − 5/P1 − 1/P2) before → after, top 5 things that matter
- User frustrations: screen | what happens | why it hurts | fix made; predicted Play reviews per persona (before → after)
- Senior UX/UI findings: **before → after screenshots side by side**; visual-QA mismatch table (Light/Dark)
- **Suggestions awaiting approval** (none of these were applied): flow changes (screen | current flow | suggested flow | why | effort, with a mockup), screens or shortcuts to add for easier navigation, missing features to add (value, effort), things to remove or simplify, business/copy/upgrade proposals. The user confirms each; then apply it and re-test
- Dead-code cleanup: every removed item (file, why it's unused, proof) and the APK/AAB size before → after, plus the one-line undo (`git revert <cleanup commit>`)
- QA results: scenario matrix per pack and level (PASS/FAIL/NOT RUN), crashes/ANRs found and fixed with traces, compatibility/performance numbers, **final test results** (build, lint, unit, UI, screenshot, monkey seeds × events, StrictMode, a11y counts)
- Release gate checklist with status
- Still open + why · what couldn't be tested here and how to run it · **Open decisions for the user** (removals, design deviations, copy/brand, anything needing approval)
Also deliver: the **fixed prototype** published as a clickable complete-app preview, or the **coding-agent fix prompt** (+ patch); and raw evidence (`findings.json`, screenshots, logs) only where useful.
Finish with a short summary: verdict, what was fixed, a test-results table, and the proposals awaiting approval.

## 10. Cleanup (always ask first, never delete silently)

From the first step, keep `audit-ledger.md` listing everything the audit creates or changes, each marked KEEP or TEMP:
- **Files**: screenshots, UI dumps, diffs, logs, `findings.json`, `states.json`, `inventory.md`, `contract.md`, scratch scripts (`/tmp/audit-tools/`), drafts, patches
- **Test-only code**: debug seeder/receiver, StrictMode block, temp logs, fixtures; new Maestro flows, UI tests and screenshot tests (often worth keeping, so ask)
- **Device state**: seeded data, permissions, font scale, `wm size`/density, locale, dark mode, airplane mode, clock/auto-time, Don't-keep-activities, rotation, battery overrides, installed test APKs
At the end, ask with AskUserQuestion (multi-select): delete screenshots/dumps/logs (except those the report links)? remove test-only code? keep or delete new tests? wipe seeded data (`pm clear`) and restore device settings? delete scratch files? Default if unanswered or unattended: keep the report, its screenshots, real fixes, new tests, `.audit/decisions.md` and the audit branch/tag, and delete nothing else. After the answer:
- Delete or revert only what was approved. Check with `git status`/`git diff` that no stray files remain and that no test-only code reaches the release build (grep for the seeder/StrictMode block outside `src/debug`).
- Restore the device: `settings put system font_scale 1.0`, `wm size reset`, `wm density reset`, `cmd uimode night no` (or the user's original), `cmd locale set-app-locales <pkg> --locales ""`, `cmd connectivity airplane-mode disable`, `settings put global always_finish_activities 0`, `settings put global auto_time 1`, `settings put system accelerometer_rotation 1`, `dumpsys battery reset`, `pm reset-permissions -p <pkg>`, and `pm clear <pkg>` only if approved.
- Rebuild + smoke test, so removing test code didn't break anything.
- Report in one line what was removed, what was kept and the space freed.

## Rules
- Safety rules come first: fix inside the flow; never delete or change the flow without the user's OK.
- One question card at the start, one at the end, nothing in between.
- Real evidence or it's not a finding. Scanner output is a lead, not a bug.
- Be honest about coverage: NOT RUN is a valid result, but "passed" without running is not.
- Severity is about users, reviews and the store, not code style.
- Test-only code lives in `src/debug` or behind `BuildConfig.DEBUG`, and is tracked in the ledger.
- Never click real ads, and never make real purchases outside license-tester accounts.
- Speed: fan-out in one message, merge as results arrive, and reuse Maestro/screenshot baselines every round.

---

## Tools (the user's scripts, online on GitHub)

The scripts live online so the skill works anywhere. Download the latest versions once per run into `/tmp/audit-tools/` (about 54 KB); a local copy next to this skill is only the offline backup. Run them and read their summaries; **don't read their source into context**.
```bash
T=/tmp/audit-tools; mkdir -p "$T"
SKILL_DIR=~/.claude/skills/app-audit-qa      # local backup copy, if installed with git clone
OK=1; for f in crawl_prototype.py android_static_scan.py adb_stress.sh ui_dump_check.py audit_guard.py; do
  curl -fsSL -o "$T/$f" "https://raw.githubusercontent.com/malikahmed10015/App-Audit-QA/main/scripts/$f" || OK=0; done
[ "$OK" = 1 ] || { [ -d "$SKILL_DIR/scripts" ] && cp "$SKILL_DIR"/scripts/* "$T"/ && echo "offline: using the local copy"; }
chmod +x "$T"/*; ls "$T"
```
Source: github.com/malikahmed10015/App-Audit-QA (`scripts/`, public). If neither GitHub nor a local copy works, say so in one line, do the same checks with plain `adb`/Gradle commands where possible, and mark the rest **NOT RUN**.

| Script | Use | Run |
|---|---|---|
| `crawl_prototype.py` | HTML prototypes: explores every state; dead ends, dead taps, JS errors, contrast, touch targets, overflow, clipped/overlapping text, no dark theme; re-checks in dark and at 130%/200% text. Writes `findings.json`, `states.json`, `shots/` | `python3 crawl_prototype.py index.html out/ [--max-states 80] [--no-variants] [--width 412 --height 915]` (needs `pip install playwright --break-system-packages && python3 -m playwright install chromium`) |
| `android_static_scan.py` | Kotlin/Java/Compose/Manifest/Gradle: crash, ANR, lifecycle, security, policy and release-gate risks (targetSdk, Billing, 16 KB, test ad ids, exported, cleartext…). Prints counts + 3 samples per rule; P3 hidden; skips `audit:keep` lines | `python3 android_static_scan.py <project> out/static.json [--write-baseline] [--baseline .audit/scan-baseline.json] [--all]` |
| `adb_stress.sh` | Phone/emulator: screen matrix (small/normal/large/tablet + landscape, each with screenshot + UI dump + short monkey + optional Maestro journey), rotation, dark mode, font scale, locale/RTL, process death, don't-keep-activities, memory trim, offline, permission revoke, interruptions, back-trap probe, monkey, jank, memory; crash + ANR traces. Refuses a real phone without consent; restores every setting on exit | `[QUICK=1] [ALLOW_REAL_DEVICE=1] [ALLOW_UNINSTALL=1 OLD_APK=old.apk NEW_APK=new.apk] [MAESTRO_FLOW=flows/smoke.yaml] bash adb_stress.sh <package> out/adb [events]` |
| `ui_dump_check.py` | UI Automator dumps (Views + Compose): touch targets < 48dp, unlabeled clickables, content under status/nav bar, overlapping targets, text at the edge, screens with no exit | `python3 ui_dump_check.py out/adb/ui/*.xml --density <dpi>` (single screen: `adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml out/<screen>.xml`) |
| `audit_guard.py` | After every fix group: fails on deletions outside the cleanup commit, work off the audit branch, signing/keystore/google-services changes; lists version/SDK, billing, permission, navigation changes needing approval | `python3 audit_guard.py audit-baseline-<date>` (exit 1 = revert) |

### StrictMode (debug builds only, Application.onCreate)
```kotlin
if (BuildConfig.DEBUG) {
    StrictMode.setThreadPolicy(StrictMode.ThreadPolicy.Builder().detectAll().penaltyLog().build())
    StrictMode.setVmPolicy(StrictMode.VmPolicy.Builder().detectLeakedClosableObjects().detectActivityLeaks().detectLeakedRegistrationObjects().penaltyLog().build())
}
// gate: adb logcat | grep -c "StrictMode policy violation"  == 0 after all journeys + monkey
```

### Accessibility checks inside UI tests
- Compose: `androidx.compose.ui:ui-test-junit4-accessibility`, then `composeTestRule.enableAccessibilityChecks()` in each test (fails on low contrast, small targets, missing labels).
- Views/Espresso: `androidx.test.espresso:espresso-accessibility`, `AccessibilityChecks.enable().setRunChecksFromRootView(true)`.
Run each journey test in Light and Dark and at fontScale 2f (`@Config(fontScale = 2f)` with Robolectric, or `adb shell settings put system font_scale 2.0`).

### Screenshot tests vs design (no emulator needed)
Roborazzi (Robolectric) or Paparazzi: one test per screen × {Light, Dark} × {each accent} × {font 1.0, 2.0}, with the same sample data as the design. Record with `./gradlew recordRoborazziDebug`, compare to the design reference, and after fixes use `verifyRoborazziDebug` as the regression gate.

### Maestro journey template (one file per journey, re-run every round)
```yaml
appId: com.example.app
---
- clearState            # first-time user; remove for daily-user runs
- launchApp
- takeScreenshot: 01_first_launch
- tapOn: "Get started"
- tapOn:
    id: "primary_action"
- inputText: "Test 😀 very long input to check wrapping and limits"
- tapOn: "Save"
- assertVisible: "Saved"
- takeScreenshot: 02_saved
- longPressOn: "Test"
- tapOn: "Delete"
- assertVisible: "Undo"
- tapOn: "Undo"
- back
- takeScreenshot: 03_back_home
```
Run all: `maestro test flows/` (install: `curl -fsSL https://get.maestro.mobile.dev | bash`).

### Seed data, clock and locale
- Seed 1,000+ realistic items with a debug-only seeder (debug menu or debug receiver: `adb shell am broadcast -a <pkg>.DEBUG_SEED --ei count 1000 -p <pkg>`). Add one if missing; never ship it.
- Clock jumps (emulator, `adb root`): `adb shell settings put global auto_time 0; adb shell date 022923592028.00`, then month end, year end, DST.
- Per-app locale (API 33+): `adb shell cmd locale set-app-locales <pkg> --locales de-DE` (number formats), `ar` (RTL).
- 16 KB check: `zipalign -c -P 16 -v 4 app-release.apk`, and run on an Android 15+ emulator image with 16 KB page size (`adb shell getconf PAGE_SIZE` → 16384).
