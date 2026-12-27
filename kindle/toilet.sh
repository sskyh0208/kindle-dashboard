#!/bin/sh
# Name: Toilet Dashboard
# Author: me
# 止め方: 電源ボタンを長押しして再起動（設定は何も残りません）
URL="https://raw.githubusercontent.com/sskyh0208/kindle-dashboard/main/dashboard.png"
HOURS="1 6 7 12 18"          # 画像を取りに行く時刻（時）
IMG=/mnt/us/dashboard.png
TMP=/tmp/dashboard.new
LOG=/mnt/us/toilet.log
RTC=${RTC:-/sys/class/rtc}
STATE=${STATE:-/sys/power/state}

log() { echo "$(date '+%m-%d %H:%M:%S') $*" >> "$LOG"; }

# 画面側のプログラムを止めても終わらないよう、自分を切り離して起動し直す
if [ "$1" != "run" ]; then
  cp "${SELF:-/mnt/us/documents/toilet.sh}" /tmp/toilet.sh
  if command -v setsid > /dev/null; then
    setsid sh /tmp/toilet.sh run > /dev/null 2>&1 < /dev/null &
  else
    nohup sh /tmp/toilet.sh run > /dev/null 2>&1 < /dev/null &
  fi
  exit 0
fi
[ -f /tmp/toilet.pid ] && kill -0 "$(cat /tmp/toilet.pid)" 2>/dev/null && exit 0
echo $$ > /tmp/toilet.pid

fetch() {
  lipc-set-prop com.lab126.cmd wirelessEnable 1
  i=0
  while [ $i -lt 60 ]; do
    [ "$(lipc-get-prop com.lab126.wifid cmState 2>/dev/null)" = "CONNECTED" ] && break
    sleep 1; i=$((i+1))
  done
  n=0
  while [ $n -lt 3 ]; do
    code=$(curl -sS -m 40 -o "$TMP" -w '%{http_code}' "$URL?t=$(date +%s)" 2>>"$LOG")
    if [ "$code" = "200" ] && [ "$(dd if="$TMP" bs=1 skip=1 count=3 2>/dev/null)" = "PNG" ]; then
      mv "$TMP" "$IMG"; log "fetch ok (wifi ${i}s)"; return 0
    fi
    log "fetch failed: http=$code wifi=${i}s"; n=$((n+1)); sleep 5
  done
  return 1
}

show() {
  eips -c; sleep 1
  eips -f -g "$IMG"
  b=$(lipc-get-prop com.lab126.powerd battLevel 2>/dev/null)
  log "battery ${b}%"
  [ -n "$b" ] && [ "$b" -le 15 ] && eips 1 1 " Battery $b% - please charge "
}

# 次の更新時刻までの秒数
next_wait() {
  h=$(date +%H); m=$(date +%M); s=$(date +%S)
  now=$(( ${h#0}*3600 + ${m#0}*60 + ${s#0} ))
  for t in $HOURS; do
    [ $((t*3600)) -gt $((now+60)) ] && { echo $((t*3600-now)); return; }
  done
  echo $((86400 - now + ${HOURS%% *}*3600))
}

# 指定秒数スリープ。電源ボタンで起こされたらすぐ戻る（=その場で更新）
nap() {
  start=$(date +%s)
  for r in "$RTC"/rtc*; do
    [ -w "$r/wakealarm" ] || continue
    echo 0 > "$r/wakealarm" 2>/dev/null
    echo "+$1" > "$r/wakealarm" 2>/dev/null
  done
  sync
  echo mem > "$STATE" 2>>"$LOG"
  slept=$(( $(date +%s) - start ))
  log "nap: wanted ${1}s, slept ${slept}s"
  # スリープに入れなかったとき（充電中など）は普通に待つ
  if [ $slept -lt 15 ] && [ "$1" -gt 15 ]; then sleep $(( $1 - slept )); fi
}

log "=== start"
lipc-set-prop com.lab126.powerd preventScreenSaver 1
sleep 2
stop lab126_gui >> "$LOG" 2>&1
sleep 3
lipc-set-prop com.lab126.powerd flIntensity 0

first=1
while true; do
  fetch
  show
  lipc-set-prop com.lab126.cmd wirelessEnable 0
  sleep 5
  if [ $first = 1 ]; then first=0; nap 120; else nap "$(next_wait)"; fi
done
