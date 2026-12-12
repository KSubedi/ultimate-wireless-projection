#!/system/bin/sh
# One-shot export for a future installed shortcut. The caller supplies the
# mounted USB root and NEMESIS log directory. The drive owner creates an
# empty UWP-EXPORT-LOGS file at the drive root to opt in.
# Output may contain personal data. Review it before sharing.
set -eu

if [ "$#" -ne 2 ] || [ ! -d "$1" ] || [ ! -d "$2" ]; then
    echo "Usage: export-projection-logs.sh USB_ROOT NEMESIS_DIR" >&2
    exit 2
fi
usb=$(cd "$1" && pwd -P)
source_dir=$(cd "$2" && pwd -P)
marker=$usb/UWP-EXPORT-LOGS
if [ ! -f "$marker" ] || [ -L "$marker" ] || [ -s "$marker" ]; then
    echo "USB export requires an empty UWP-EXPORT-LOGS file." >&2
    exit 2
fi

# Only the projection package logs used by the Leafia kit.
set --
for name in wireless.carplay.aa wireless.projection projection.tbt wireless.carplay.bt carplay.wifi.audio projection.menu; do
    log_file=$source_dir/$name.log
    if [ -f "$log_file" ] && [ ! -L "$log_file" ] && [ -r "$log_file" ]; then
        set -- "$@" "$log_file"
    fi
done
if [ "$#" -eq 0 ]; then
    echo "No projection logs are available." >&2
    exit 1
fi

run=1
while :; do
    output=$usb/UWP-LOGS-$run
    mkdir "$output" 2>/dev/null && break
    if [ ! -e "$output" ] && [ ! -L "$output" ]; then
        echo "Could not create an export directory on the USB drive." >&2
        exit 1
    fi
    run=$((run + 1))
done

for log_file do
    dest=$output/${log_file##*/}
    cp "$log_file" "$dest.tmp"
    mv "$dest.tmp" "$dest"
done
printf '%s\n' 'Export complete. Review these logs before sharing.' > "$output/COMPLETE.txt"
sync
printf '%s\n' "$output"
