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
