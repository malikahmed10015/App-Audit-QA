# App Audit QA: scripts

Test scripts used by the **app-audit-qa** skill (Claude) to audit Android apps and HTML app prototypes before publishing on Google Play.

The skill downloads these at run time, so it stays small. You can also run them by hand.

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
