---
name: "app-audit-qa"
description: "Release-ready audit, QA and fix loop for any Android app (any niche; Kotlin/Compose source, APK) or HTML app prototype, run the way a QA firm would before launch. Use when the user says \"audit the app\", \"QA test\", \"test all scenarios\", \"find friction/dead ends\", \"crash/ANR free\", \"UX/UI review and fix\", \"make it ready to publish\" or \"app audit\"."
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

## Scripts (write to a scratch dir, e.g. `/tmp/audit-tools/`, then run)

### crawl_prototype.py (HTML prototypes: explores every state, finds dead ends, dead clicks, JS errors, contrast, touch targets, overflow, clipped/overlapping text, no dark theme; re-checks in dark mode and at 130%/200% font scale)
`pip install playwright --break-system-packages && python3 -m playwright install chromium` if missing.
Run: `python3 crawl_prototype.py index.html out/ [--max-states 80 --width 412 --height 915]`

```python
#!/usr/bin/env python3
"""Crawl an HTML app prototype like a QA tester.

Explores every reachable screen/state by clicking every interactive element
(replaying click paths from a fresh load), then checks each state for:
  JS errors, dead clicks, dead ends (no way forward/back), WCAG contrast,
  touch targets < 44px, horizontal overflow, clipped text, tiny text,
  off-grid spacing, missing labels on icon-only buttons.
Also re-runs every state in dark mode and at 130% / 200% text zoom.

Usage: python3 crawl_prototype.py <index.html|url> <out_dir> [--max-states 80] [--width 412 --height 915]
Output: <out_dir>/findings.json, <out_dir>/states.json, <out_dir>/shots/*.png
"""
import argparse, json, hashlib, os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

CLICKABLE_JS = r"""
() => {
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > 0.05 &&
      r.bottom > 0 && r.right > 0 && r.top < innerHeight * 3 && r.left < innerWidth; };
  const sel = el => { if (el.id) return '#' + CSS.escape(el.id);
    const parts = []; let e = el;
    while (e && e.nodeType === 1 && e !== document.body) { let i = 1, s = e;
      while ((s = s.previousElementSibling)) if (s.tagName === e.tagName) i++;
      parts.unshift(e.tagName.toLowerCase() + ':nth-of-type(' + i + ')'); e = e.parentElement; }
    return 'body > ' + parts.join(' > '); };
  const all = [...document.querySelectorAll('a,button,input,select,textarea,label,summary,[onclick],[role=button],[role=tab],[role=link],[role=switch],[role=checkbox],[tabindex],[data-nav],[data-screen],[data-go]')];
  for (const el of document.querySelectorAll('div,span,li,img,svg,section,article,p,i'))
    if (getComputedStyle(el).cursor === 'pointer' && !all.includes(el)) all.push(el);
  // drop elements whose clickable ancestor is already listed (avoid double clicks)
  const set = new Set(all);
  const out = [];
  for (const el of all) {
    if (!vis(el) || el.disabled) continue;
    let p = el.parentElement, nested = false;
    while (p) { if (set.has(p) && getComputedStyle(el).cursor !== 'pointer' && el.tagName !== 'BUTTON' && el.tagName !== 'A') { nested = true; break; } p = p.parentElement; }
    if (nested) continue;
    const r = el.getBoundingClientRect();
    const label = (el.getAttribute('aria-label') || el.innerText || el.value || el.title || el.getAttribute('alt') || '').trim().slice(0, 60);
    out.push({ sel: sel(el), tag: el.tagName.toLowerCase(), type: el.type || '', label, w: Math.round(r.width), h: Math.round(r.height) });
  }
  return out;
}
"""

SIGNATURE_JS = r"""
() => { const vis = [];
  const walk = n => { for (const c of n.children) { const r = c.getBoundingClientRect(); const s = getComputedStyle(c);
      if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity < 0.05) continue;
      if (r.width > 0 && r.height > 0 && r.top < innerHeight && r.bottom > 0 && r.left < innerWidth && r.right > 0) {
        if (!c.children.length && c.innerText) vis.push(c.innerText.trim().slice(0, 40)); }
      walk(c); } };
  walk(document.body); return location.hash + '|' + vis.slice(0, 60).join('|'); }
"""

AUDIT_JS = r"""
() => {
  const F = [];
  const parse = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lum = c => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const blend = (top, bot) => ({ r: top.r * top.a + bot.r * (1 - top.a), g: top.g * top.a + bot.g * (1 - top.a), b: top.b * top.a + bot.b * (1 - top.a), a: 1 });
  const bgOf = el => { const stack = []; let e = el, img = false;
    while (e && e.nodeType === 1) { const s = getComputedStyle(e); if (s.backgroundImage && s.backgroundImage !== 'none') img = true;
      const c = parse(s.backgroundColor); if (c && c.a > 0) { stack.push(c); if (c.a >= 1) break; } e = e.parentElement; }
    let bg = { r: 255, g: 255, b: 255, a: 1 }; for (let i = stack.length - 1; i >= 0; i--) bg = blend(stack[i], bg); return { bg, img }; };
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none' && r.top < innerHeight * 4 && r.bottom > 0; };
  const name = el => (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 50);
  // text checks
  const seen = new Set();
  for (const el of document.querySelectorAll('body *')) {
    if (!vis(el)) continue;
    const s = getComputedStyle(el);
    const ownText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length);
    if (ownText) {
      const fs = parseFloat(s.fontSize), fw = +s.fontWeight || 400;
      const fg = parse(s.color); const { bg, img } = bgOf(el);
      if (fg) { const f = blend({ ...fg, a: fg.a * (+s.opacity || 1) }, bg); const L1 = lum(f), L2 = lum(bg);
        const ratio = (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
        const large = fs >= 24 || (fs >= 18.66 && fw >= 700); const need = large ? 3 : 4.5;
        if (ratio < need && !img) F.push({ rule: 'contrast', sev: ratio < 3 ? 'P1' : 'P2', text: name(el), detail: `ratio ${ratio.toFixed(2)} < ${need} (fg ${s.color} on bg rgb(${bg.r|0},${bg.g|0},${bg.b|0}), ${fs}px/${fw})` }); }
      if (fs < 11) F.push({ rule: 'tiny-text', sev: 'P2', text: name(el), detail: `${fs}px` });
      if ((s.textOverflow === 'ellipsis' || s.overflow === 'hidden' || s.overflowX === 'hidden') && el.scrollWidth > el.clientWidth + 1)
        F.push({ rule: 'clipped-text', sev: 'P2', text: name(el), detail: `scrollWidth ${el.scrollWidth} > ${el.clientWidth}` });
      if (s.overflow === 'hidden' && el.scrollHeight > el.clientHeight + 2 && s.webkitLineClamp === 'none')
        F.push({ rule: 'clipped-text-vertical', sev: 'P2', text: name(el), detail: `scrollHeight ${el.scrollHeight} > ${el.clientHeight}` });
    }
    // off-grid spacing (4px grid)
    for (const p of ['paddingTop', 'paddingLeft', 'marginTop', 'gap']) { const v = parseFloat(s[p]); if (v > 2 && v % 2 !== 0 && !seen.has(p + v)) { seen.add(p + v); F.push({ rule: 'off-grid-spacing', sev: 'P3', text: name(el), detail: `${p} ${v}px not on 4/8 grid` }); } }
  }
  // interactive checks
  for (const el of document.querySelectorAll('a,button,input,select,[role=button],[onclick],[role=tab],[role=switch]')) {
    if (!vis(el)) continue; const r = el.getBoundingClientRect();
    if ((r.width < 44 || r.height < 44) && !['checkbox', 'radio'].includes(el.type) && el.tagName !== 'INPUT') {
      // allow if padded hit area via ::before is impossible to detect; flag anyway as P2
      F.push({ rule: 'touch-target', sev: r.width < 32 || r.height < 32 ? 'P1' : 'P2', text: name(el), detail: `${Math.round(r.width)}x${Math.round(r.height)}px < 48dp` }); }
    const txt = (el.innerText || '').trim(); const lab = el.getAttribute('aria-label') || el.title || (el.querySelector('img[alt]') || {}).alt;
    if (!txt && !lab && el.tagName !== 'INPUT') F.push({ rule: 'no-accessible-name', sev: 'P2', text: el.outerHTML.slice(0, 80), detail: 'icon-only control without aria-label' });
  }
  for (const el of document.querySelectorAll('input,textarea,select')) { if (!vis(el)) continue;
    const id = el.id; const has = el.getAttribute('aria-label') || el.placeholder || (id && document.querySelector(`label[for="${id}"]`)) || el.closest('label');
    if (!has) F.push({ rule: 'input-no-label', sev: 'P2', text: el.outerHTML.slice(0, 80), detail: 'field has no label/placeholder' }); }
  const VW = window.__VW || innerWidth;
  if (document.documentElement.scrollWidth > VW + 1) {
    const wide = [...document.querySelectorAll('body *')].filter(e => vis(e) && e.getBoundingClientRect().right > VW + 1 && getComputedStyle(e).position !== 'fixed').map(name).slice(0, 3).join(' / ');
    F.push({ rule: 'horizontal-overflow', sev: 'P1', text: wide || 'page', detail: `content width ${document.documentElement.scrollWidth} > screen ${VW}` }); }
  // overlapping elements: leaf text boxes overlapping siblings
  const leaves = [...document.querySelectorAll('body *')].filter(e => vis(e) && !e.children.length && e.innerText && e.innerText.trim()).slice(0, 400);
  for (let i = 0; i < leaves.length; i++) for (let j = i + 1; j < leaves.length; j++) {
    const a = leaves[i].getBoundingClientRect(), b = leaves[j].getBoundingClientRect();
    const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left), oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
    if (ox > 4 && oy > 4 && !leaves[i].contains(leaves[j]) && !leaves[j].contains(leaves[i])) F.push({ rule: 'overlap', sev: 'P1', text: name(leaves[i]) + ' ⟂ ' + name(leaves[j]), detail: `overlap ${ox|0}x${oy|0}px` }); }
  return F;
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('target'); ap.add_argument('out')
    ap.add_argument('--max-states', type=int, default=80)
    ap.add_argument('--max-clicks', type=int, default=40)
    ap.add_argument('--width', type=int, default=412); ap.add_argument('--height', type=int, default=915)
    ap.add_argument('--no-variants', action='store_true', help='skip dark mode / font-scale re-runs')
    a = ap.parse_args()
    url = a.target if a.target.startswith('http') else Path(a.target).resolve().as_uri()
    out = Path(a.out); (out / 'shots').mkdir(parents=True, exist_ok=True)
    findings, states, edges = [], {}, []
    errors = []

    with sync_playwright() as p:
        br = p.chromium.launch()
        ctx = br.new_context(viewport={'width': a.width, 'height': a.height}, device_scale_factor=1, has_touch=True, is_mobile=True)
        ctx.add_init_script(f'window.__VW = {a.width}')
        page = ctx.new_page()
        cur_path = {'v': []}
        page.on('pageerror', lambda e: errors.append({'rule': 'js-exception', 'sev': 'P0', 'text': str(e)[:200], 'path': list(cur_path['v'])}))
        page.on('console', lambda m: m.type == 'error' and errors.append({'rule': 'console-error', 'sev': 'P1', 'text': m.text[:200], 'path': list(cur_path['v'])}))
        page.on('dialog', lambda d: d.dismiss())

        def load(path):
            cur_path['v'] = []
            page.goto(url, wait_until='load'); page.wait_for_timeout(500)
            for s in path:
                cur_path['v'].append(s)
                try: page.click(s, timeout=1500, force=True); page.wait_for_timeout(250)
                except Exception: return False
            return True

        def sig():
            return hashlib.md5(page.evaluate(SIGNATURE_JS).encode()).hexdigest()[:10]

        t0 = time.time()
        load([]); root = sig()
        states[root] = {'path': [], 'title': page.title()}
        queue = [root]
        while queue and len(states) < a.max_states and time.time() - t0 < 900:
            sid = queue.pop(0); path = states[sid]['path']
            if not load(path): continue
            page.screenshot(path=str(out / 'shots' / f'{sid}.png'))
            for f in page.evaluate(AUDIT_JS): f['state'] = sid; findings.append(f)
            clickables = page.evaluate(CLICKABLE_JS)[: a.max_clicks]
            states[sid]['clickables'] = len(clickables)
            outgoing = 0
            for c in clickables:
                if not load(path): break
                before = sig(); html_before = page.evaluate('document.body.innerHTML.length')
                try:
                    if c['tag'] in ('input', 'textarea') and c['type'] not in ('checkbox', 'radio', 'button', 'submit', 'range'):
                        page.fill(c['sel'], 'Test 123 😀 ' + 'x' * 120, timeout=1500)  # long + emoji input
                    else:
                        page.click(c['sel'], timeout=1500, force=True)
                    page.wait_for_timeout(300)
                except Exception as e:
                    findings.append({'rule': 'unclickable', 'sev': 'P2', 'state': sid, 'text': c['label'], 'detail': str(e)[:120]}); continue
                after = sig(); changed = after != before or page.evaluate('document.body.innerHTML.length') != html_before
                if not changed and c['tag'] not in ('input', 'textarea', 'select', 'label'):
                    findings.append({'rule': 'dead-click', 'sev': 'P1', 'state': sid, 'text': c['label'] or c['sel'][-60:], 'detail': 'tap produced no visible change (no nav, no feedback)'})
                if after != before:
                    outgoing += 1; edges.append([sid, after, c['label']])
                    if after not in states:
                        states[after] = {'path': path + [c['sel']], 'via': c['label']}; queue.append(after)
            states[sid]['outgoing'] = outgoing
        # dead ends: states with no outgoing transitions at all
        for sid, s in states.items():
            if s.get('outgoing') == 0 and sid != root:
                findings.append({'rule': 'dead-end', 'sev': 'P0', 'state': sid, 'text': s.get('via', ''), 'detail': 'screen has no control that leads anywhere (no back/close/next)'})
        # variants: dark mode + font scale per state
        if not a.no_variants:
            for scheme, zoom in (('dark', 1.0), ('light', 1.3), ('light', 2.0)):
                v = br.new_context(viewport={'width': a.width, 'height': a.height}, color_scheme=scheme, has_touch=True, is_mobile=True)
                v.add_init_script(f'window.__VW = {a.width}')
                vp = v.new_page(); vp.on('dialog', lambda d: d.dismiss())
                tag = f'{scheme}@{zoom}'
                for sid, s in list(states.items())[:40]:
                    try:
                        vp.goto(url, wait_until='load'); vp.wait_for_timeout(300)
                        for sel in s['path']: vp.click(sel, timeout=1500, force=True); vp.wait_for_timeout(200)
                        if zoom != 1.0:  # Android font scale: measure all sizes first, then apply (no compounding)
                            vp.evaluate(f"(() => {{ const els=[...document.querySelectorAll('body *')]; const fs=els.map(e=>parseFloat(getComputedStyle(e).fontSize)); els.forEach((e,i)=>e.style.fontSize=(fs[i]*{zoom})+'px'); }})()"); vp.wait_for_timeout(150)
                        for f in vp.evaluate(AUDIT_JS):
                            if f['rule'] in ('contrast', 'horizontal-overflow', 'clipped-text', 'overlap', 'clipped-text-vertical'):
                                f['state'] = sid; f['variant'] = tag; findings.append(f)
                        if scheme == 'dark' and sid == root and vp.evaluate("(() => { const c = getComputedStyle(document.body).backgroundColor; const m = c.match(/\\d+/g); return !m || (+m[0] + +m[1] + +m[2]) > 600 || c === 'rgba(0, 0, 0, 0)'; })()"):
                            findings.append({'rule': 'no-dark-theme', 'sev': 'P2', 'state': sid, 'text': 'app', 'detail': 'prefers-color-scheme: dark has no effect — app stays light (check if a dark theme is promised/expected)'})
                        if sid == root or len(s['path']) <= 1: vp.screenshot(path=str(out / 'shots' / f'{sid}_{tag}.png'))
                    except Exception: pass
                v.close()
        br.close()

    findings += errors
    # dedupe
    uniq, keyed = [], {}
    for f in findings:
        k = (f['rule'], f.get('text', ''), f.get('state', ''))
        if k in keyed:
            v = f.get('variant')
            if v: keyed[k].setdefault('also_in', []).append(v)
            continue
        if f.get('variant'): f['only_in'] = f.pop('variant')
        keyed[k] = f; uniq.append(f)
    order = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}
    uniq.sort(key=lambda f: (order.get(f['sev'], 9), f['rule']))
    (out / 'findings.json').write_text(json.dumps(uniq, indent=1, ensure_ascii=False))
    (out / 'states.json').write_text(json.dumps({'states': states, 'edges': edges}, indent=1, ensure_ascii=False))
    from collections import Counter
    print(f'states explored: {len(states)}  transitions: {len(edges)}  findings: {len(uniq)}')
    for (r, s), n in sorted(Counter((f['rule'], f['sev']) for f in uniq).items(), key=lambda x: order.get(x[0][1], 9)):
        print(f'  {s} {r}: {n}')


if __name__ == '__main__':
    main()
```

### android_static_scan.py (Kotlin/Java/Compose/Manifest/Gradle: crash, ANR, lifecycle, security, policy and release-gate risk signals)
Run: `python3 android_static_scan.py <project_root> out/static.json`

```python
#!/usr/bin/env python3
"""Static crash / ANR / lifecycle / UX-risk scan for an Android (Kotlin/Java/Compose) project.

Usage: python3 android_static_scan.py <project_root> [out.json] [--all] [--baseline .audit/scan-baseline.json] [--write-baseline]
Prints a short summary (counts + 3 sample hits per rule); P3 hidden unless --all. Writes JSON if out path given.
--baseline skips hits already accepted on an earlier run; --write-baseline saves this run's hits as accepted.
These are RISK signals: every hit must be opened and confirmed before it is reported as a bug.
"""
import json, os, re, sys, hashlib
from pathlib import Path

R = []  # (id, sev, category, regex, message, file_glob)
def rule(i, sev, cat, rx, msg, glob=('.kt', '.java')): R.append((i, sev, cat, re.compile(rx), msg, glob))

# ---- crash risks
rule('KT-BANGBANG', 'P1', 'crash', r'[\w\)\]]!!(?!=)', '`!!` force-unwrap: NPE if null (prefer ?: / requireNotNull with message)')
rule('LATEINIT', 'P2', 'crash', r'\blateinit\s+var\b', 'lateinit: UninitializedPropertyAccessException if read before set (check process-death / config-change paths)')
rule('UNSAFE-CAST', 'P2', 'crash', r'\)\s+as\s+[A-Z]\w+(?!\?)|\bas\s+[A-Z]\w*(Activity|Fragment|Manager|Service)\b(?!\?)', 'hard cast: ClassCastException (use as?)')
rule('LIST-FIRST', 'P2', 'crash', r'\.(first|last|single)\(\)', 'first()/last()/single() throw on empty list (use firstOrNull)')
rule('INDEX-ACCESS', 'P3', 'crash', r'\[(0|1|index|position|i)\]', 'unchecked index access: IndexOutOfBounds on empty/short data (verify bounds)')
rule('PARSE-NUM', 'P2', 'crash', r'\.to(Int|Long|Double|Float)\(\)', 'toInt()/toDouble() throws NumberFormatException on user input (use toIntOrNull)')
rule('START-ACT', 'P2', 'crash', r'startActivity\(', 'startActivity: ActivityNotFoundException for implicit intents (share, store, browser, settings) — wrap in try/catch or resolveActivity')
rule('GETSYS', 'P3', 'crash', r'getSystemService\([^)]*\)\s+as\s+\w+(?!\?)', 'system service hard cast can be null on some OEMs/TV/Go devices')
rule('FRAG-REQUIRE', 'P2', 'crash', r'require(Context|Activity|View)\(\)', 'requireContext/Activity in async callback crashes after detach')
rule('NAV-DOUBLE', 'P2', 'crash', r'navController\.navigate\(|\.navigate\(', 'navigate on double-tap → "destination not found"/duplicate screen; debounce or check current destination')
rule('ERROR-THROW', 'P3', 'crash', r'\b(TODO\(|throw\s+NotImplementedError|error\()', 'TODO()/error() reachable at runtime crashes')
rule('PENDINGINTENT', 'P1', 'crash', r'PendingIntent\.get\w+\([^)]*\b0\s*\)', 'PendingIntent flags 0: crashes on Android 12+ (need FLAG_IMMUTABLE/MUTABLE)')
rule('REGISTER-RECV', 'P1', 'crash', r'registerReceiver\((?![^)]*RECEIVER_(NOT_)?EXPORTED)', 'registerReceiver without RECEIVER_EXPORTED/NOT_EXPORTED crashes on targetSdk 34+')
rule('FGS-START', 'P1', 'crash', r'startForegroundService\(|startForeground\(', 'FGS: needs foregroundServiceType + permission (API 34) and startForeground within ~5s, background start restrictions (API 31+)')
rule('EXACT-ALARM', 'P1', 'crash', r'setExact(AndAllowWhileIdle)?\(|setAlarmClock\(', 'exact alarms need canScheduleExactAlarms() check (API 31+/33 denied by default) → SecurityException')
rule('NOTIF-PERM', 'P2', 'ux', r'NotificationManagerCompat\.from\([^)]*\)\.notify|notificationManager\.notify', 'notify(): on API 33+ check POST_NOTIFICATIONS granted; otherwise silently nothing shown')
rule('MEDIA-PROJ', 'P1', 'crash', r'MediaProjection|createScreenCaptureIntent', 'MediaProjection needs FGS type mediaProjection started before getMediaProjection (API 34)')
rule('CURSOR', 'P2', 'crash', r'\.query\(|getColumnIndexOrThrow', 'ContentResolver cursor: null cursor / missing column on some OEMs; close cursor (use .use {})')
rule('BITMAP', 'P2', 'crash', r'BitmapFactory\.decode|createBitmap\(', 'full-size bitmap decode → OOM on large photos; use inSampleSize / Coil sizing')
rule('WEBVIEW', 'P3', 'crash', r'\bWebView\(', 'WebView ctor crashes when WebView package updating/missing — catch and fall back')
rule('RUNCATCHING-SWALLOW', 'P3', 'ux', r'catch\s*\(\s*\w+\s*:\s*(Exception|Throwable)\s*\)\s*\{\s*\}', 'swallowed exception: silent failure, user gets no feedback')
# ---- ANR / main-thread risks
rule('RUNBLOCKING', 'P0', 'anr', r'\brunBlocking\b', 'runBlocking on main thread → ANR')
rule('SLEEP', 'P1', 'anr', r'Thread\.sleep\(', 'Thread.sleep: ANR if on main thread')
rule('MAIN-DB', 'P0', 'anr', r'allowMainThreadQueries\(\)', 'Room main-thread queries → jank/ANR')
rule('PREFS-COMMIT', 'P2', 'anr', r'\.commit\(\)', 'SharedPreferences.commit() is synchronous disk I/O (use apply()/DataStore)')
rule('NET-MAIN', 'P1', 'anr', r'\.execute\(\)\s*$|HttpURLConnection|URL\([^)]*\)\.(openStream|readText)', 'blocking network call — must be on Dispatchers.IO')
rule('GLOBALSCOPE', 'P2', 'lifecycle', r'GlobalScope\.', 'GlobalScope leaks work beyond screen lifecycle (use viewModelScope/lifecycleScope)')
rule('DISPATCH-MAIN-IO', 'P2', 'anr', r'withContext\(Dispatchers\.Main\)\s*\{[^}]*(File|readBytes|query|decode)', 'I/O inside Main context')
rule('FILE-IO', 'P3', 'anr', r'\b(readText|readBytes|writeText|writeBytes|listFiles|walkTopDown|copyTo)\(', 'file I/O — verify it runs off the main thread (big folders = ANR)')
rule('RECEIVER-WORK', 'P2', 'anr', r'override fun onReceive\(', 'BroadcastReceiver.onReceive has ~10s budget on main thread; use goAsync()/WorkManager for work')
rule('PACKAGE-LIST', 'P2', 'anr', r'getInstalled(Packages|Applications)\(|queryIntentActivities\(', 'package enumeration is slow (hundreds ms+) — off main thread; QUERY_ALL_PACKAGES policy')
# ---- Compose
rule('COMPOSE-COLLECT', 'P2', 'lifecycle', r'\.collectAsState\(', 'collectAsState keeps collecting in background; prefer collectAsStateWithLifecycle')
rule('COMPOSE-LAZY-KEY', 'P3', 'ux', r'items\((?![^)]*key\s*=)[^)]*\)\s*\{', 'Lazy items without key: wrong item state/animations after reorder/delete')
rule('COMPOSE-SIDE', 'P1', 'crash', r'@Composable[\s\S]{0,400}?\n\s*(viewModel\.\w+\(|navController\.navigate)', 'possible side effect directly in composition (runs every recomposition) — wrap in LaunchedEffect/onClick')
rule('COMPOSE-REMEMBER-VM', 'P2', 'lifecycle', r'remember\s*\{\s*\w+ViewModel\(', 'ViewModel created with remember — lost on config change, use viewModel()/koinViewModel()')
rule('HARDCODED-DP', 'P3', 'ui', r'\b(\d*[13579])\.dp\b', 'odd dp value (not on 4/8dp grid) — check spacing token usage')
rule('HARDCODED-COLOR', 'P3', 'ui', r'Color\(0x[0-9A-Fa-f]{8}\)', 'hard-coded color outside theme: breaks dark mode/consistency (use MaterialTheme.colorScheme / tokens)')
rule('HARDCODED-SP', 'P3', 'ui', r'fontSize\s*=\s*\d+\.sp', 'hard-coded font size outside typography scale')
rule('SMALL-TEXT', 'P2', 'ui', r'\b([0-9]|10)\.sp\b', 'text < 11sp: unreadable for many users')
rule('FIXED-HEIGHT-TEXT', 'P2', 'ui', r'\.height\(\d+\.dp\)[\s\S]{0,120}Text\(', 'fixed height around Text clips at large font scale')
rule('NO-CONTENTDESC', 'P2', 'a11y', r'contentDescription\s*=\s*null', 'icon without contentDescription — fine if decorative, not if it is the only label of a button')
rule('CLICK-SMALL', 'P2', 'a11y', r'\.size\((1\d|2\d|3\d)\.dp\)[\s\S]{0,80}clickable|IconButton[\s\S]{0,60}\.size\((1\d|2\d|3\d)\.dp\)', 'clickable < 48dp touch target')
rule('HARDCODED-STRING', 'P3', 'i18n', r'Text\(\s*"[A-Za-z][^"]{3,}"', 'hard-coded UI string (not translatable, inconsistent copy)')
# ---- security / release hygiene
rule('API-KEY', 'P1', 'security', r'AIza[0-9A-Za-z_\-]{35}|sk-[A-Za-z0-9]{20,}|"[A-Za-z0-9]{32,}"\s*//\s*key', 'hard-coded API key/secret in source: restrict the key or move it server-side')
rule('TEST-AD-ID', 'P1', 'release', r'ca-app-pub-3940256099942544', 'Google TEST ad unit id: must be debug-only; release must use real ids (and real ids must never be clicked in testing)')
rule('LOG-PII', 'P3', 'security', r'Log\.[dviwe]\(.*(email|phone|token|password|pin|location|lat|lng)', 'possible personal data in logs')
rule('CLEARTEXT-URL', 'P2', 'security', r'"http://(?!localhost|127\.0\.0\.1|10\.0\.2\.2)', 'cleartext http URL: blocked by default on API 28+, and a privacy risk')

def scan_manifest(root, F):
    uses_fgs = any('startForeground' in p.read_text(errors='ignore') for p in root.rglob('*.kt') if 'build' not in p.parts)
    for m in root.rglob('AndroidManifest.xml'):
        if 'build' in m.parts: continue
        t = m.read_text(errors='ignore')
        for comp in re.finditer(r'<(activity|service|receiver|provider)\b([^>]*)>([\s\S]*?)</\1>|<(activity|service|receiver|provider)\b([^>]*)/>', t):
            attrs = comp.group(2) or comp.group(5) or ''; body = comp.group(3) or ''
            if '<intent-filter' in body and 'android:exported' not in attrs:
                F.append(dict(id='MANIFEST-EXPORTED', sev='P0', cat='crash', file=str(m), line=t[:comp.start()].count('\n') + 1, code=attrs.strip()[:100], msg='component with intent-filter missing android:exported (install fails on API 31+)'))
            if (comp.group(1) or comp.group(4)) == 'service' and 'foregroundServiceType' not in attrs and uses_fgs:
                F.append(dict(id='MANIFEST-FGS-TYPE', sev='P1', cat='crash', file=str(m), line=t[:comp.start()].count('\n') + 1, code=attrs.strip()[:100], msg='service may be foreground but has no foregroundServiceType (API 34 crash)'))
        perms = set(re.findall(r'uses-permission[^>]*android:name="([^"]+)"', t))
        for p_ in perms:
            if p_.endswith(('CAMERA', 'RECORD_AUDIO', 'ACCESS_FINE_LOCATION', 'READ_MEDIA_IMAGES', 'READ_EXTERNAL_STORAGE', 'POST_NOTIFICATIONS', 'READ_CONTACTS', 'BLUETOOTH_CONNECT')):
                F.append(dict(id='RUNTIME-PERM', sev='P2', cat='scenario', file=str(m), line=0, code=p_, msg=f'runtime permission {p_.split(".")[-1]}: test grant / deny / "don\'t ask again" / revoke-in-settings-while-running flows; each needs rationale + settings deep link'))
        if re.search(r'usesCleartextTraffic="true"', t):
            F.append(dict(id='CLEARTEXT', sev='P2', cat='security', file=str(m), line=0, code='usesCleartextTraffic', msg='cleartext traffic allowed app-wide: use a network security config for specific hosts only'))
        if re.search(r'android:debuggable="true"', t):
            F.append(dict(id='DEBUGGABLE', sev='P0', cat='release', file=str(m), line=0, code='debuggable', msg='debuggable in manifest: Play rejects it, remove it'))
        if '<application' in t and 'dataExtractionRules' not in t and 'fullBackupContent' not in t:
            F.append(dict(id='BACKUP-RULES', sev='P3', cat='security', file=str(m), line=0, code='', msg='no backup rules: decide what Google backup/device transfer may copy (exclude secrets, PIN, tokens)'))
        if 'QUERY_ALL_PACKAGES' in t or 'MANAGE_EXTERNAL_STORAGE' in t or 'SYSTEM_ALERT_WINDOW' in t or 'BIND_ACCESSIBILITY_SERVICE' in t:
            F.append(dict(id='SENSITIVE-PERM', sev='P2', cat='policy', file=str(m), line=0, code='', msg='sensitive permission declared: Play policy declaration + in-app disclosure screen required; test denied path'))
    for g in list(root.rglob('build.gradle.kts')) + list(root.rglob('build.gradle')):
        t = g.read_text(errors='ignore')
        mt = re.search(r'targetSdk\w*\s*=?\s*(\d+)', t)
        if mt and int(mt.group(1)) < 36:
            F.append(dict(id='TARGET-SDK', sev='P0', cat='release', file=str(g), line=0, code=mt.group(0), msg='targetSdk < 36: since Aug 31 2026 Play requires API 36 for new apps and updates (re-check the current rule). Raising it changes behaviour: re-test edge-to-edge, predictive back, permissions'))
        mv = re.search(r'versionCode\s*=?\s*(\d+)', t)
        if mv: F.append(dict(id='VERSION', sev='P3', cat='release', file=str(g), line=0, code=mv.group(0), msg='bump versionCode/versionName above the last uploaded build before release'))
        if re.search(r'externalNativeBuild|ndkVersion|jniLibs', t) or any(root.rglob('*.so')):
            F.append(dict(id='16KB', sev='P1', cat='release', file=str(g), line=0, code='native code', msg='native libs present: must support 16 KB page size (AGP 8.5.1+/NDK r28+, updated SDKs); verify with `zipalign -c -P 16 -v 4 app.apk` and a 16 KB emulator'))
        if re.search(r'isMinifyEnabled\s*=\s*true|minifyEnabled\s+true', t):
            F.append(dict(id='R8', sev='P2', cat='crash', file=str(g), line=0, code='minify on', msg='R8 on: run the RELEASE build in tests — missing keep rules (Gson/serialization/reflection) crash only in release'))


def scan_deps(root, F):
    for g in list(root.rglob('*.gradle*')) + list(root.rglob('libs.versions.toml')):
        if 'build' in g.parts: continue
        t = g.read_text(errors='ignore')
        for m in re.finditer(r'billing(?:-ktx)?["\']?\s*[:=]\s*["\']?(?:com\.android\.billingclient:billing(?:-ktx)?:)?(\d+)\.', t):
            if int(m.group(1)) < 8:
                F.append(dict(id='BILLING-VERSION', sev='P0', cat='release', file=str(g), line=t[:m.start()].count('\n') + 1, code=m.group(0)[:80], msg='Play Billing Library < 8: new apps/updates rejected since Aug 31 2026 (re-check current rule)'))
        for lib, why in (('play-services-ads', 'AdMob: needs UMP consent (EEA/UK), test ids in debug, ad placement policy'), ('firebase-crashlytics', 'crash reporting present: verify release mapping upload'), ('play-services-location', 'location: background-location disclosure + permission declaration if used in background')):
            if lib in t: F.append(dict(id='DEP-' + lib.upper(), sev='P3', cat='release', file=str(g), line=0, code=lib, msg=why))

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = sys.argv[1:]
    root = Path(args[0]); out = args[1] if len(args) > 1 and args[1].endswith('.json') else None
    base_path = Path(flags[flags.index('--baseline') + 1]) if '--baseline' in flags else root / '.audit' / 'scan-baseline.json'
    F = []
    for f in root.rglob('*'):
        if f.suffix not in ('.kt', '.java') or any(x in f.parts for x in ('build', '.gradle', 'test', 'androidTest')): continue
        lines = f.read_text(errors='ignore').splitlines()
        text = '\n'.join(lines)
        for i, sev, cat, rx, msg, glob in R:
            if f.suffix not in glob: continue
            if i == 'COMPOSE-SIDE':
                for m in rx.finditer(text):
                    ln = text[:m.end()].count('\n') + 1; F.append(dict(id=i, sev=sev, cat=cat, file=str(f), line=ln, code=lines[ln - 1].strip()[:140], msg=msg))
                continue
            for n, l in enumerate(lines, 1):
                s = l.strip()
                if s.startswith(('//', '*', 'import ')) or 'audit:keep' in l: continue  # audit:keep = intentional, never flag
                if rx.search(l): F.append(dict(id=i, sev=sev, cat=cat, file=str(f), line=n, code=s[:140], msg=msg))
    scan_manifest(root, F); scan_deps(root, F)
    for x in F:  # stable fingerprint: rule + file + code text (survives line moves)
        rel = os.path.relpath(x['file'], root)
        code = re.sub(r'\s+', '', x['code'])
        x['fp'] = hashlib.md5((x['id'] + '|' + rel + '|' + code).encode()).hexdigest()[:12]
    accepted = set(json.loads(base_path.read_text())) if base_path.exists() and '--write-baseline' not in flags else set()
    new = [x for x in F if x['fp'] not in accepted]
    if '--write-baseline' in flags:
        base_path.parent.mkdir(parents=True, exist_ok=True); base_path.write_text(json.dumps(sorted({x['fp'] for x in F})))
        print(f'baseline written: {len(F)} hits accepted -> {base_path}')
    order = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}
    new.sort(key=lambda x: (order[x['sev']], x['cat'], x['id']))
    shown = new if '--all' in flags else [x for x in new if x['sev'] != 'P3']
    from collections import defaultdict
    groups = defaultdict(list)
    for x in shown: groups[(x['sev'], x['id'])].append(x)
    print(f"{len(new)} new risk signals ({len(F) - len(new)} accepted in baseline, {len(new) - len(shown)} P3 hidden; --all shows them)")
    for (sv, i), xs in sorted(groups.items(), key=lambda k: (order[k[0][0]], -len(k[1]))):
        print(f'  {sv} {i}: {len(xs)}  - {xs[0]["msg"][:90]}')
        for x in xs[:3]: print(f'      {Path(x["file"]).name}:{x["line"]}  {x["code"][:90]}')
    if out: Path(out).write_text(json.dumps(new, indent=1))

if __name__ == '__main__':
    main()
```

### adb_stress.sh (device/emulator: upgrade with data, cold start, rotation, dark mode, font scale, small/large screens, RTL and locale numbers, process death, don't-keep-activities, memory trim, offline, permission revoke, interruptions (call, battery saver, screen off, Doze), back-trap probe, monkey ×3 seeds, jank, memory; collects crashes + ANR traces)
Run: `bash adb_stress.sh <package> out/adb [5000]` (optional `OLD_APK=… NEW_APK=…` for the upgrade test)

```bash
#!/usr/bin/env bash
# Dynamic crash / ANR / scenario stress for an installed Android app on a device or emulator.
# Usage: bash adb_stress.sh <package> <out_dir> [monkey_events]   (QUICK=1 for the short run: 1 seed x 1500, 2 screen sizes)
# Optional: MAESTRO_FLOW=flows/smoke.yaml runs that journey on every screen size
# Needs: adb with exactly one device (emulator or USB). Install the RELEASE (minified) build first if one exists.
# Optional upgrade test: OLD_APK=prev_release.apk NEW_APK=new.apk bash adb_stress.sh <package> <out_dir>
# Safety: a real phone needs ALLOW_REAL_DEVICE=1 (the user agrees once, in the start card); every changed setting, incl. screen size/density, is restored on exit.
set -u
PKG="$1"; OUT="$2"; QUICK="${QUICK:-0}"; DEF=5000; [ "$QUICK" = 1 ] && DEF=1500; EVENTS="${3:-$DEF}"; mkdir -p "$OUT/shots" "$OUT/ui"
[ "$(adb devices | grep -cw device)" = 1 ] || { echo "STOP: connect exactly one phone/emulator (adb devices)"; exit 2; }
A() { adb shell "$@" 2>/dev/null; }

# ---- SAFETY: emulator only unless the user agreed; remember settings and always put them back
IS_EMU=$( { [ "$(A getprop ro.kernel.qemu | tr -d '\r')" = "1" ] || adb get-serialno | grep -q '^emulator-'; } && echo 1 || echo 0 )
if [ "$IS_EMU" != 1 ] && [ "${ALLOW_REAL_DEVICE:-0}" != 1 ]; then
  echo "STOP: this looks like a real phone. The stress test revokes permissions, changes system settings and taps randomly."
  echo "Use an emulator, or rerun with ALLOW_REAL_DEVICE=1 only after the user agrees."; exit 2; fi
g() { v=$(A settings get "$1" "$2" | tr -d '\r'); [ -z "$v" ] || [ "$v" = "null" ] && echo "$3" || echo "$v"; }
[ -n "$(A pm path "$PKG")" ] || { echo "STOP: $PKG is not installed on the device"; exit 2; }
MSAFE="--pct-syskeys 2 --pct-appswitch 5"; [ "$IS_EMU" != 1 ] && MSAFE="--pct-syskeys 0 --pct-appswitch 0 --pct-anyevent 0"  # real phone: no home/volume/power/app-switch events
O_WMS=$(A wm size | tr -d '\r' | awk -F': ' '/Override/{print $2}'); O_WMD=$(A wm density | tr -d '\r' | awk -F': ' '/Override/{print $2}')
O_STAY=$(g global stay_on_while_plugged_in 0); A svc power stayon usb
O_FONT=$(g system font_scale 1.0); O_AROT=$(g system accelerometer_rotation 1); O_UROT=$(g system user_rotation 0)
O_LOWP=$(g global low_power 0); O_AFA=$(g global always_finish_activities 0); O_AIR=$(g global airplane_mode_on 0)
O_NIGHT=$(A cmd uimode night | tr -d '\r' | awk '{print $NF}'); O_NIGHT=${O_NIGHT:-no}
restore() {
  A settings put system font_scale "$O_FONT"; A settings put system accelerometer_rotation "$O_AROT"; A settings put system user_rotation "$O_UROT"
  A settings put global low_power "$O_LOWP"; A settings put global always_finish_activities "$O_AFA"; A cmd uimode night "$O_NIGHT"
  [ "$O_AIR" = 1 ] && A cmd connectivity airplane-mode enable || A cmd connectivity airplane-mode disable
  if [ -n "$O_WMS" ]; then A wm size "$O_WMS"; else A wm size reset; fi; if [ -n "$O_WMD" ]; then A wm density "$O_WMD"; else A wm density reset; fi
  A settings put global stay_on_while_plugged_in "$O_STAY"; A dumpsys battery reset; A cmd locale set-app-locales "$PKG" --locales ""
  echo "[restore] device settings put back to what they were before the test"; }
trap restore EXIT; trap "exit 130" INT TERM
snap() { adb exec-out screencap -p > "$OUT/shots/$1.png" 2>/dev/null; }
launch() { A monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null; sleep 3; }
alive() { [ -n "$(A pidof "$PKG")" ]; }
log() { echo "[$(date +%T)] $*" | tee -a "$OUT/run.log"; }

adb logcat -c; A rm -f /data/anr/* 2>/dev/null
adb logcat -v threadtime > "$OUT/logcat.txt" & LOGPID=$!

if [ -n "${OLD_APK:-}" ] && [ -n "${NEW_APK:-}" ] && [ "$IS_EMU" != 1 ] && [ "${ALLOW_UNINSTALL:-0}" != 1 ]; then
  log "SKIP upgrade test: it uninstalls the app (wipes its data) and this is a real phone. Rerun with ALLOW_UNINSTALL=1 only if the user agrees."
elif [ -n "${OLD_APK:-}" ] && [ -n "${NEW_APK:-}" ]; then
  log "0. upgrade from previous version keeps user data (DB/prefs migration)"
  adb uninstall "$PKG" >/dev/null 2>&1; adb install "$OLD_APK" >/dev/null; launch; A monkey -p "$PKG" --throttle 200 300 >/dev/null; snap before_upgrade
  adb install -r "$NEW_APK" >/dev/null; launch; snap after_upgrade; alive || log "CRASH after upgrade (check Room migrations / prefs keys)"
fi

log "1. cold start time"
A am force-stop "$PKG"; A am start -W -n "$(A cmd package resolve-activity --brief "$PKG" | tail -1)" | tee "$OUT/coldstart.txt"

log "2. StrictMode-style checks (enable via dev settings where possible)"
A setprop debug.strictmode 1 || true

log "3. config changes: rotation, dark mode, font scale 1.3/2.0, display size, locale RTL"
launch; snap base
A settings put system accelerometer_rotation 0
for r in 1 0; do A settings put system user_rotation $r; sleep 2; done; snap rotation; alive || log "CRASH after rotation"
A cmd uimode night yes; sleep 2; snap dark; alive || log "CRASH after dark mode"
A cmd uimode night no
for fs in 1.3 2.0; do A settings put system font_scale $fs; sleep 2; launch; snap "font_$fs"; alive || log "CRASH at font scale $fs"; done
A settings put system font_scale 1.0

log "3b. screen matrix: every size gets a screenshot, a UI dump (run ui_dump_check.py on $OUT/ui/), a short monkey and the Maestro journey if given"
PROFILES="small:720x1280:320 normal:1080x2400:420 large:1440x3200:560 tablet:1600x2560:320"
[ "$QUICK" = 1 ] && PROFILES="small:720x1280:320 tablet:1600x2560:320"
for p in $PROFILES; do n=${p%%:*}; r=${p#*:}; sz=${r%%:*}; dn=${r#*:}
  A wm size "$sz"; A wm density "$dn"; sleep 2; launch; snap "size_$n"
  A uiautomator dump /sdcard/ui_$n.xml >/dev/null; adb pull /sdcard/ui_$n.xml "$OUT/ui/$n.xml" >/dev/null 2>&1; A rm -f /sdcard/ui_$n.xml
  A monkey -p "$PKG" -s 7 $MSAFE --throttle 150 200 >/dev/null; alive || log "CRASH on $n screen ($sz @ ${dn}dpi)"; snap "size_${n}_after"
  if [ -n "${MAESTRO_FLOW:-}" ] && command -v maestro >/dev/null; then maestro test "$MAESTRO_FLOW" > "$OUT/maestro_$n.txt" 2>&1 || log "Maestro journey FAILED on $n screen"; fi
done
A wm size 1080x2400; A wm density 420; A settings put system user_rotation 1; sleep 2; launch; snap size_landscape
A uiautomator dump /sdcard/ui_land.xml >/dev/null; adb pull /sdcard/ui_land.xml "$OUT/ui/landscape.xml" >/dev/null 2>&1; A rm -f /sdcard/ui_land.xml
alive || log "CRASH in landscape"; A settings put system user_rotation 0
if [ -n "$O_WMS" ]; then A wm size "$O_WMS"; else A wm size reset; fi; if [ -n "$O_WMD" ]; then A wm density "$O_WMD"; else A wm density reset; fi
A cmd locale set-app-locales "$PKG" --locales de-DE 2>/dev/null && { sleep 2; launch; snap locale_de_numbers; A cmd locale set-app-locales "$PKG" --locales ""; }
[ "$QUICK" != 1 ] && A cmd locale set-app-locales "$PKG" --locales ar 2>/dev/null && { sleep 2; launch; snap rtl_ar; A cmd locale set-app-locales "$PKG" --locales ""; }

log "4. process death (restore from background)"
launch; A input keyevent KEYCODE_HOME; sleep 1; A am kill "$PKG"; sleep 1
A monkey -p "$PKG" -c android.intent.category.LAUNCHER 1 >/dev/null; sleep 3; snap after_process_death; alive || log "CRASH on restore after process death"
A settings put global always_finish_activities 1; launch; A monkey -p "$PKG" --throttle 300 200 >/dev/null; A settings put global always_finish_activities 0
log "   (don't-keep-activities pass done)"

log "5. memory pressure"
[ "$QUICK" != 1 ] && launch; A am send-trim-memory "$PKG" RUNNING_CRITICAL; sleep 1; A am send-trim-memory "$PKG" COMPLETE; sleep 1; alive || log "CRASH on trim memory"

log "6. offline / flaky network"
A cmd connectivity airplane-mode enable; sleep 2; launch; A monkey -p "$PKG" --throttle 250 300 >/dev/null; snap offline
A cmd connectivity airplane-mode disable; sleep 3

log "7. permissions: revoke every runtime permission while app is running"
launch
for p in $(A dumpsys package "$PKG" | grep -oE 'android\.permission\.[A-Z_]+: granted=true' | cut -d: -f1 | sort -u); do
  A pm revoke "$PKG" "$p" && log "   revoked $p"; done
sleep 2; launch; A monkey -p "$PKG" --throttle 250 300 >/dev/null; alive || log "CRASH after permission revoke"
A pm reset-permissions -p "$PKG" 2>/dev/null

log "7b. interruptions: phone call, battery saver + 4% battery, screen off/on mid-flow, Doze"
launch; adb emu gsm call 5551234 >/dev/null 2>&1 && { sleep 3; adb emu gsm cancel 5551234 >/dev/null 2>&1; sleep 2; alive || log "CRASH after incoming call"; }
A dumpsys battery set level 4; A settings put global low_power 1; sleep 2; launch; snap battery_saver; alive || log "CRASH in battery saver"
A settings put global low_power 0; A dumpsys battery reset
A input keyevent KEYCODE_POWER; sleep 2; A input keyevent KEYCODE_WAKEUP; A wm dismiss-keyguard; sleep 1; alive || log "CRASH after screen off/on"
[ "$QUICK" != 1 ] && A dumpsys deviceidle force-idle >/dev/null && sleep 3; A dumpsys deviceidle unforce >/dev/null; launch; alive || log "CRASH after Doze"

log "8. back-stack / dead-end probe: press BACK repeatedly from deep screens"
ITER="1 2 3"; [ "$QUICK" = 1 ] && ITER="1"
for i in $ITER; do launch; A monkey -p "$PKG" --pct-touch 80 --pct-nav 0 --pct-majornav 0 --throttle 200 40 >/dev/null
  for b in 1 2 3 4 5 6; do A input keyevent KEYCODE_BACK; sleep 0.4; done
  [ "$(A dumpsys activity activities | grep -c "$PKG")" -gt 0 ] && log "   back x6 from random depth still inside app (check for back-trap)"; done

log "9. monkey fuzz ($EVENTS events per seed, rapid taps = double-tap / race conditions)"
SEEDS="11 222 3333"; [ "$QUICK" = 1 ] && SEEDS="11"
for seed in $SEEDS; do
  A monkey -p "$PKG" -s $seed --throttle 60 $MSAFE --ignore-security-exceptions -v "$EVENTS" > "$OUT/monkey_$seed.txt"
  grep -qE 'CRASH|NOT RESPONDING' "$OUT/monkey_$seed.txt" && log "   seed $seed: CRASH/ANR — see monkey_$seed.txt"; done

log "10. jank + memory"
launch; A dumpsys gfxinfo "$PKG" reset >/dev/null; A monkey -p "$PKG" --throttle 120 400 >/dev/null
A dumpsys gfxinfo "$PKG" | grep -E 'Janky frames|90th|95th|99th' | tee "$OUT/jank.txt"
A dumpsys meminfo "$PKG" | grep -E 'TOTAL PSS|TOTAL:' | head -2 | tee "$OUT/mem.txt"

kill $LOGPID 2>/dev/null
adb pull /data/anr "$OUT/anr" >/dev/null 2>&1
grep -nE "FATAL EXCEPTION|AndroidRuntime: Process: $PKG|ANR in $PKG|StrictMode policy violation|Skipped [0-9]{2,} frames" "$OUT/logcat.txt" > "$OUT/problems.txt"
log "DONE. crashes: $(grep -c 'FATAL EXCEPTION' "$OUT/logcat.txt")  ANRs: $(grep -c "ANR in $PKG" "$OUT/logcat.txt")  strictmode: $(grep -c 'StrictMode' "$OUT/logcat.txt")"
log "Stack traces: grep -A30 'FATAL EXCEPTION' $OUT/logcat.txt ; ANR traces in $OUT/anr/"
```

### ui_dump_check.py (on device, Views and Compose: touch targets < 48dp, unlabeled clickables, content under status/nav bar, overlapping targets, text at screen edge, screens with no exit)
Run on each screen: `adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml out/<screen>.xml`, then `python3 ui_dump_check.py out/*.xml --density <dpi>`. Repeat in Dark and at font 200%.

```python
#!/usr/bin/env python3
"""On-device UI check from a UI Automator dump (works for Views AND Compose).

Flags per screen: touch targets < 48dp, icon-only clickables with no label,
clickables overlapping each other, content under the status/nav bar (inset bugs),
text cut at the screen edge, and screen has no clickable to leave it (possible dead end).

Usage (on each screen, after navigating there):
  adb shell uiautomator dump /sdcard/ui.xml && adb pull /sdcard/ui.xml out/<screen>.xml
  python3 ui_dump_check.py out/*.xml --density $(adb shell wm density | grep -oE '[0-9]+' | tail -1)
"""
import argparse, json, re, sys
import xml.etree.ElementTree as ET

def box(b):
    x1, y1, x2, y2 = map(int, re.findall(r'\d+', b)); return x1, y1, x2, y2

def lab(n):  # Compose merges child semantics: fall back to descendants
    return n.get('text') or n.get('content-desc') or next((c.get('text') or c.get('content-desc') for c in n.iter('node') if (c.get('text') or c.get('content-desc'))), '')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('dumps', nargs='+'); ap.add_argument('--density', type=int, default=420)
    ap.add_argument('--status-bar-dp', type=int, default=24); ap.add_argument('--nav-bar-dp', type=int, default=24)
    a = ap.parse_args(); s = a.density / 160; F = []
    for path in a.dumps:
        root = ET.parse(path).getroot(); nodes = list(root.iter('node'))
        if not nodes: continue
        W, H = box(nodes[0].get('bounds'))[2:]
        clicks = [n for n in nodes if n.get('clickable') == 'true' or n.get('long-clickable') == 'true' or n.get('checkable') == 'true']
        for n in clicks:
            x1, y1, x2, y2 = box(n.get('bounds')); w, h = (x2 - x1) / s, (y2 - y1) / s
            if w <= 0 or h <= 0: continue
            label = lab(n)
            name = label or n.get('resource-id') or n.get('class')
            if w < 48 or h < 48: F.append(dict(screen=path, rule='touch-target', sev='P1' if min(w, h) < 40 else 'P2', el=name, detail=f'{w:.0f}x{h:.0f}dp < 48dp'))
            if not label: F.append(dict(screen=path, rule='no-label', sev='P2', el=n.get('resource-id') or n.get('class'), detail='clickable with no text/contentDescription (TalkBack reads nothing)'))
            if y1 < a.status_bar_dp * s and y2 > 0 and h < 200: F.append(dict(screen=path, rule='under-status-bar', sev='P1', el=name, detail=f'top {y1/s:.0f}dp < status bar {a.status_bar_dp}dp (edge-to-edge insets)'))
            if y2 > H - a.nav_bar_dp * s and h < 200: F.append(dict(screen=path, rule='under-nav-bar', sev='P1', el=name, detail=f'bottom {y2/s:.0f}dp inside nav bar area'))
        for i, p in enumerate(clicks):
            for q in clicks[i + 1:]:
                a1, b1, c1, d1 = box(p.get('bounds')); a2, b2, c2, d2 = box(q.get('bounds'))
                inside = (a1 <= a2 and b1 <= b2 and c1 >= c2 and d1 >= d2) or (a2 <= a1 and b2 <= b1 and c2 >= c1 and d2 >= d1)
                ox, oy = min(c1, c2) - max(a1, a2), min(d1, d2) - max(b1, b2)
                if ox > 4 * s and oy > 4 * s and not inside:
                    F.append(dict(screen=path, rule='overlapping-targets', sev='P1', el=f'{lab(p)} / {lab(q)}', detail=f'{ox/s:.0f}x{oy/s:.0f}dp overlap'))
        for n in nodes:
            if n.get('text'):
                x1, y1, x2, y2 = box(n.get('bounds'))
                if x2 >= W - 1 or x1 <= 0 and x2 - x1 < W: F.append(dict(screen=path, rule='text-at-edge', sev='P2', el=n.get('text')[:40], detail='text touches screen edge (clipped or missing padding)'))
        if not clicks: F.append(dict(screen=path, rule='no-exit', sev='P1', el='screen', detail='no clickable element — only system back can leave (check dead end)'))
    order = {'P0': 0, 'P1': 1, 'P2': 2}; F.sort(key=lambda f: order[f['sev']])
    print(json.dumps(F, indent=1, ensure_ascii=False)); print(f'{len(F)} findings', file=sys.stderr)

if __name__ == '__main__':
    main()
```

### audit_guard.py (hard safety check after every fix group: blocks unapproved deletions and protected-file changes, lists flow/identity/permission/billing changes that need approval)
Run from the project root: `python3 audit_guard.py audit-baseline-<date>` (exit 1 = revert).

```python
#!/usr/bin/env python3
"""Hard safety check for the audit's own commits. Run from the project root after every fix group:

    python3 audit_guard.py audit-baseline-<date>

Compares the baseline tag with HEAD and FAILS (exit 1) when the audit:
  - works outside an audit/* branch
  - deleted files outside the dead-code cleanup commit ("chore(audit): remove unused ...")
  - touched signing/secrets files (keystore, keystore.properties, google-services.json)
It WARNS (exit 0, listed as "needs approval") on changes the user must approve first:
  applicationId/namespace, versionCode/Name, min/target/compileSdk, billing/product ids,
  permissions added/removed, navigation changes (new routes/destinations), commits > 10 files or > 300 lines.
"""
import re, subprocess, sys

def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True).stdout

def main():
    if len(sys.argv) < 2: sys.exit('usage: audit_guard.py <baseline-ref>')
    base = sys.argv[1]; fail, warn = [], []
    branch = git('rev-parse', '--abbrev-ref', 'HEAD').strip()
    if not branch.startswith('audit/'): fail.append(f'working on "{branch}", not an audit/* branch')
    # deletions must come only from the cleanup commit
    for line in git('log', '--diff-filter=D', '--name-only', '--format=@@%s', f'{base}..HEAD').splitlines():
        if line.startswith('@@'): msg = line[2:]; continue
        if line.strip() and not msg.lower().startswith('chore(audit): remove unused'):
            fail.append(f'deleted outside the cleanup commit: {line}  (commit "{msg}")')
    changed = git('diff', '--name-only', f'{base}..HEAD').split()
    for f in changed:
        if re.search(r'\.(jks|keystore)$|keystore\.properties$|google-services\.json$|signing', f, re.I):
            fail.append(f'protected file changed: {f}')
    diff = git('diff', '-U0', f'{base}..HEAD')
    cur = ''
    for l in diff.splitlines():
        if l.startswith('+++ b/'): cur = l[6:]; continue
        if not l.startswith(('+', '-')) or l.startswith(('+++', '---')): continue
        body = l[1:]
        if re.search(r'\b(applicationId|namespace|versionCode|versionName|minSdk|targetSdk|compileSdk)\b', body):
            warn.append(f'{cur}: build identity/SDK line changed: {body.strip()[:80]}')
        if re.search(r'billingclient|productId|ProductId|sku', body):
            warn.append(f'{cur}: billing/product line changed: {body.strip()[:80]}')
        if 'uses-permission' in body:
            warn.append(f'{cur}: permission {"added" if l[0] == "+" else "removed"}: {body.strip()[:80]}')
        if l[0] == '+' and (re.search(r'\bcomposable\s*[<(]|\bnavigation\s*[<(]|entry\s*<|<fragment\b|<action\b|NavKey|@Serializable\s+(data\s+)?object\s+\w+Route', body) or 'navigation' in cur.lower()):
            warn.append(f'{cur}: possible flow change (new route/destination): {body.strip()[:80]}')
    for c in git('rev-list', f'{base}..HEAD').split():
        st = git('show', '--shortstat', '--format=%s', c).strip().splitlines()
        if len(st) < 2: continue
        m = re.search(r'(\d+) files? changed(?:, (\d+) insertions?\(\+\))?(?:, (\d+) deletions?)?', st[-1])
        if m:
            files, lines = int(m.group(1)), int(m.group(2) or 0) + int(m.group(3) or 0)
            if (files > 10 or lines > 300) and not st[0].lower().startswith('chore(audit): remove unused'):
                warn.append(f'large commit "{st[0][:60]}": {files} files, {lines} lines (revert; put it in the end list)')
    for x in fail: print('FAIL  ', x)
    for x in dict.fromkeys(warn): print('NEEDS APPROVAL  ', x)
    print(f'guard: {len(fail)} failures, {len(set(warn))} items needing approval')
    sys.exit(1 if fail else 0)

if __name__ == '__main__':
    main()
```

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