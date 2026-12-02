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
