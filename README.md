# App Audit QA

A Claude skill that audits, tests and fixes Android apps (Kotlin/Compose source or APK) and HTML app prototypes, the way a QA firm would before a Google Play launch, until the app is ready to publish.

| File | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | The skill: the full audit, QA and fix process Claude follows |
| [`scripts/`](scripts) | The test scripts the skill runs (also usable by hand) |

## Install the skill

**Claude Code (any computer):**

```bash
git clone https://github.com/malikahmed10015/App-Audit-QA.git ~/.claude/skills/app-audit-qa
```

On Windows (PowerShell):

```powershell
git clone https://github.com/malikahmed10015/App-Audit-QA.git "$env:USERPROFILE\.claude\skills\app-audit-qa"
```

**Claude app (claude.ai or desktop):** download this repo as a ZIP (**Code → Download ZIP**), then upload it in **Settings → Capabilities → Skills**.

To update later, run `git pull` inside that folder.

## Use it

Ask Claude something like **"audit the app"**, **"QA test all scenarios"**, **"find dead ends"** or **"make it ready to publish"**, and point it at your project folder, APK or `index.html` prototype.

## Scripts

`SKILL.md` stays small: it runs the scripts from the `scripts/` folder next to it, or downloads them from this repo if that folder isn't there. You can also run them by hand.

| Script | What it does |
|---|---|
| `scripts/crawl_prototype.py` | Opens an HTML app prototype like a tester: taps every button, maps every screen, and finds dead ends, dead taps, JS errors, low contrast, small touch targets, overflow, clipped/overlapping text and missing dark mode. Re-checks in dark mode and at 130% / 200% text size. |
| `scripts/android_static_scan.py` | Scans Kotlin/Java/Compose code, the manifest and Gradle for crash, ANR, lifecycle, security and Play release risks (target API, Billing version, 16 KB, test ad ids…). Supports a baseline so accepted warnings aren't raised again. |
| `scripts/adb_stress.sh` | On a phone or emulator: screen sizes (small → tablet + landscape), rotation, dark mode, font scale, locale/RTL, process death, offline, permission revoke, interruptions, monkey fuzz, jank and memory. Collects crashes and ANR traces. Restores every setting afterwards. |
| `scripts/ui_dump_check.py` | Checks UI Automator dumps (Views and Compose) for touch targets < 48dp, unlabeled buttons, content under the status/nav bar, overlapping targets, text at the screen edge and screens with no exit. |
| `scripts/audit_guard.py` | Safety check after every fix: fails on unapproved deletions and signing/keystore changes, and lists version/SDK, billing, permission and navigation changes that need approval. |

## Get the scripts

```bash
mkdir -p /tmp/audit-tools && cd /tmp/audit-tools
for f in crawl_prototype.py android_static_scan.py adb_stress.sh ui_dump_check.py audit_guard.py; do
  curl -fsSL -o "$f" "https://raw.githubusercontent.com/malikahmed10015/App-Audit-QA/main/scripts/$f"
done
chmod +x *.sh *.py
```

## Quick use

```bash
python3 android_static_scan.py /path/to/project out/static.json          # code scan (add --write-baseline on the first run)
python3 crawl_prototype.py index.html out/proto                          # HTML prototype crawl (needs: pip install playwright; playwright install chromium)
QUICK=1 bash adb_stress.sh com.your.app out/adb                          # emulator
ALLOW_REAL_DEVICE=1 QUICK=1 bash adb_stress.sh com.your.app out/adb      # real phone (settings are restored after)
python3 ui_dump_check.py out/adb/ui/*.xml --density 420                  # UI checks per screen size
python3 audit_guard.py audit-baseline-2026-12-02                         # after each fix commit
```

## Safety

- `adb_stress.sh` refuses a real phone unless `ALLOW_REAL_DEVICE=1`, and restores font size, screen size/density, rotation, dark mode, airplane mode, battery and stay-awake settings on exit, even if interrupted.
- The upgrade test (it uninstalls the app) runs on a real phone only with `ALLOW_UNINSTALL=1`.
- Mark any line `// audit:keep` and the scanner will never flag it.
