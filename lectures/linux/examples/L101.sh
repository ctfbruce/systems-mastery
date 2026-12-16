#!/usr/bin/env bash
# Run under Bash. Unknowns stay visible in the report.
export LC_ALL=C
have() { command -v "$1" >/dev/null 2>&1; }
printf 'bash=%q path=%q\n' "$BASH_VERSION" "$PWD"
if have uname; then uname -srmo; else echo 'kernel=?'; fi
if have id; then id; else echo 'identity=?'; fi
if [[ -r /etc/os-release ]]; then
    while IFS= read -r field; do
        case $field in PRETTY_NAME=*) printf '%s\n' "$field";; esac
    done </etc/os-release
else
    echo 'distribution=?'
fi
printf 'printf='
command -v printf
n=0
for arg in "$@"; do
    ((++n))
    printf 'arg[%d]=%q\n' "$n" "$arg"
done
if [[ -r /sys/devices/system/cpu/online ]]; then
    read -r online </sys/devices/system/cpu/online
    printf 'online=%s\n' "$online"
else
    echo 'online=?'
fi
if have lscpu && have awk; then
    (
        set -o pipefail
        lscpu -b -p=SOCKET,CORE,CPU |
            awk -F, '!/^#/ {
                if ($1 !~ /^[0-9]+$/ || $2 !~ /^[0-9]+$/) { bad=1; next }
                if (!seen[$1,$2]++) count++
                cpus++
            }
            END { if (bad || !cpus) exit 1
                  print "online_logical=" cpus, "reported_core_pairs=" count }'
    ) || echo 'topology=?'
else
    echo 'topology=?'
fi
# Bash does this read itself so we inspect this process.
read_mask() {
    local key val
    mask='?'
    if [[ -r /proc/$BASHPID/status ]]; then
        while read -r key val; do
            if [[ $key == Cpus_allowed_list: ]]; then
                mask=$val
                break
            fi
        done </proc/"$BASHPID"/status
    fi
}
read_mask
printf 'parent=%s\n' "$mask"
first=${mask%%[,-]*}
if [[ $first =~ ^[0-9]+$ ]] && have taskset && have awk; then
    taskset -c "$first" awk '$1 == "Cpus_allowed_list:" {print "child=" $2; seen=1}
                               END { if (!seen) exit 1 }' /proc/self/status ||
        echo 'child=? (affinity probe unavailable)'
else
    echo 'child=?'
fi
read_mask
printf 'parent_after=%s\n' "$mask"
