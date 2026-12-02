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
