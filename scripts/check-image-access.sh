#!/bin/sh
# Fail when an image root carries a development access default: an account
# that needs no password, a password baked into the image, passwordless sudo,
# or a login that happens by itself.
#
# Usage: check-image-access.sh [ROOT]    (ROOT defaults to /)
set -eu

# A boolean that is on, as LightDM and GDM may read it: "1", or "true" in any case.
on='([Tt][Rr][Uu][Ee]|1)'

# A LightDM line that logs in a user or the guest by itself.
lightdm_autologin="^[[:space:]]*autologin-(user[[:space:]]*=[[:space:]]*[^[:space:]]|guest[[:space:]]*=[[:space:]]*$on)"

# agetty's autologin, quoted or not: "-a" alone or behind flags that take no
# value ("-Jaroot"), and "--autologin" or any abbreviation of it ("--autol").
agetty_autologin="--autologin|agetty.*[[:space:]][\"']?(-[8cEhiJmnNpRsUw]*a|--a[utologin]*([[:space:]=\"']|\$))"

root="${1:-/}"
root="${root%/}"
status=0

fail() {
    echo "access check: $*" >&2
    status=1
}

# has FILE REGEX: true when a line of FILE that is not a comment matches REGEX.
has() {
    [ -f "$1" ] && grep -v '^[[:space:]]*#' "$1" | grep -Eq -- "$2"
}

# has_rule FILE REGEX: "has" for sudoers, where "#" and digits is a user ID
# that starts a rule, not a comment.
has_rule() {
    [ -f "$1" ] && grep -Ev '^[[:space:]]*#([^0-9]|$)' "$1" | grep -Eq -- "$2"
}

# has_command FILE REGEX: "has" for a systemd unit, where a line that ends in
# "\" goes on in the next one that is not a comment.
has_command() {
    [ -f "$1" ] && grep -v '^[[:space:]]*[#;]' "$1" |
        sed -e :a -e '/\\$/{' -e '$!{' -e N -e 's/\\\n/ /' -e ba -e '}' -e '}' |
        grep -Eq -- "$2"
}

# /etc as shipped, plus the two places an image keeps the copy that seeds it.
for etc in etc usr/etc usr/share/factory/etc; do
    dir="$root/$etc"

    # An empty second field means no password is asked, in passwd as much as
    # in shadow. "x" defers to shadow and "!" or "*" lock the account; anything
    # else is a hash, and every machine made from the image would share it.
    for db in passwd shadow; do
        [ -f "$dir/$db" ] || continue
        while IFS=: read -r user hash _ || [ -n "$user" ]; do
            [ -n "$user" ] || continue
            case "$hash" in
                '') fail "/$etc/$db: '$user' has an empty password" ;;
                x | '!'* | '*'*) ;;
                *) fail "/$etc/$db: '$user' has a password stored in the image" ;;
            esac
        done < "$dir/$db"
    done

    if has "$dir/group" '^nopasswdlogin:[^:]*:[^:]*:.'; then
        fail "/$etc/group: nopasswdlogin has members"
    fi

    for file in "$dir/sudoers" "$dir"/sudoers.d/*; do
        if has_rule "$file" 'NOPASSWD'; then
            fail "${file#"$root"}: NOPASSWD rule"
        fi
        # "Defaults !authenticate" does for every rule what NOPASSWD does for one.
        if has_rule "$file" '![[:space:]]*authenticate'; then
            fail "${file#"$root"}: sudo authentication turned off"
        fi
    done

    for file in "$dir/lightdm/lightdm.conf" "$dir"/lightdm/lightdm.conf.d/* "$dir"/xdg/lightdm/lightdm.conf.d/*; do
        if has "$file" "$lightdm_autologin"; then
            fail "${file#"$root"}: display manager autologin"
        fi
    done

    if has "$dir/gdm/custom.conf" "^[[:space:]]*(Automatic|Timed)LoginEnable[[:space:]]*=[[:space:]]*$on"; then
        fail "/$etc/gdm/custom.conf: display manager autologin"
    fi
done

for file in "$root"/usr/share/lightdm/lightdm.conf.d/*; do
    if has "$file" "$lightdm_autologin"; then
        fail "${file#"$root"}: display manager autologin"
    fi
done

# A getty unit can be replaced whole as well as extended by a drop-in, and
# agetty spells the option in several ways (see agetty_autologin). logind starts
# consoles through autovt@, and kmscon's kmsconvt@ runs agetty too.
for dir in "$root/usr/lib/systemd/system" "$root/etc/systemd/system"; do
    for file in "$dir"/*getty*.d/* "$dir"/*getty*.service \
        "$dir"/*autovt*.d/* "$dir"/*autovt*.service \
        "$dir"/*kmscon*.d/* "$dir"/*kmscon*.service; do
        if has_command "$file" "$agetty_autologin"; then
            fail "${file#"$root"}: console autologin"
        fi
    done
done

# systemd sets the root password from these credentials at boot, so one stored
# in the image gives every machine the same password. Mkosi's RootPassword=
# writes passwd.hashed-password.root here.
for file in "$root"/usr/lib/credstore/passwd.*password.root "$root"/etc/credstore/passwd.*password.root; do
    if [ -e "$file" ]; then
        fail "${file#"$root"}: root password stored in the image"
    fi
done

# The getty units import the agetty.* and login.* credentials, also under a
# per-terminal "tty.…" name: agetty.autologin logs that user in on the console,
# and login.noauth makes login skip authentication.
for store in "$root/usr/lib/credstore" "$root/etc/credstore"; do
    for file in "$store"/agetty.autologin "$store"/tty.*.agetty.autologin \
        "$store"/login.noauth "$store"/tty.*.login.noauth; do
        if [ -e "$file" ]; then
            fail "${file#"$root"}: console autologin"
        fi
    done
done

if [ "$status" -eq 0 ]; then
    echo "access check: no development access defaults in ${root:-/}"
fi
exit "$status"
