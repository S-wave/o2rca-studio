#!/bin/sh
# Installs O²RCA Studio for the user who runs it:
#   curl -fsSL https://raw.githubusercontent.com/s-wave/o2rca-studio/main/install.sh | sh
# What Studio needs comes from the system's own package manager (that is what the password is for).
# Started without a terminal (from a Run box, or typed by an O²RCA phone) it opens a window of its own.
# Studio goes to ~/.local/share/o2rca-studio. Run it again to get the newest one; your apps in ~/o2rca-apps are not touched.
set -eu

P=   # what stands left of every line, to put it in the middle of a window of our own
say() { for l in "$@"; do printf '%s%s\n' "$P" "$l"; done; }
fail() { say "" "$*" >&2; exit 1; }
SELF=${O2_STUDIO_SELF:-https://raw.githubusercontent.com/s-wave/o2rca-studio/main/install.sh}
get() { if command -v curl >/dev/null 2>&1; then curl -fsSL "$1"; else wget -qO- "$1"; fi; }

window() {   # the same script again, in the first terminal there is
    again="U='$SELF'; (curl -fsSL \"\$U\" || wget -qO- \"\$U\") | sh -s -- window"
    for t in ptyxis gnome-terminal kgx konsole xfce4-terminal mate-terminal tilix kitty alacritty foot wezterm xdg-terminal-exec xterm; do
        command -v "$t" >/dev/null 2>&1 || continue
        case $t in
            ptyxis) set -- ptyxis --new-window --fullscreen -- ;;
            gnome-terminal) set -- gnome-terminal --full-screen -- ;;
            kgx) set -- kgx -- ;;
            konsole) set -- konsole --fullscreen -e ;;
            xfce4-terminal) set -- "$t" --fullscreen -x ;;
            mate-terminal) set -- "$t" --full-screen -x ;;
            kitty) set -- kitty --start-as=fullscreen ;;
            foot) set -- foot --fullscreen ;;
            tilix | alacritty | xterm) set -- "$t" -e ;;
            wezterm) set -- wezterm start -- ;;
            *) set -- "$t" ;;
        esac
        exec "$@" sh -c "$again"
    done
    notify-send "O²RCA Studio" "No terminal found. Open one and run the line from github.com/S-wave/o2rca-studio" 2>/dev/null || true
    exit 1
}

ended() {   # a window of our own must not vanish with the reason in it
    r=$?; rm -rf "${T:-/nonexistent}"
    if [ -n "$own" ] && [ "$r" != 0 ]; then printf '\n%sPress Enter to close. ' "$P"; read -r _ </dev/tty || true; fi
}

orca() {
    size=$(stty size </dev/tty 2>/dev/null || echo 0 0)
    [ "${size#* }" -ge 50 ] && [ "${size% *}" -ge 36 ] || return 0
    case ${LC_ALL:-${LC_CTYPE:-${LANG:-}}} in *[Uu][Tt][Ff]*) ;; *) return 0 ;; esac
    if [ -n "$own" ]; then P=$(printf '%*s' $(((${size#* } - 46) / 2)) ''); i=$(((${size% *} - 40) / 3)); while [ "$i" -gt 0 ]; do echo; i=$((i - 1)); done; fi
    while IFS= read -r l; do printf '%s%s\n' "${P:-  }" "$l"; sleep .03; done <<'O'
                ⣿⣿⣦
                ⣿⣿⣿⣷⣄
                ⢸⣿⣿⢿⣿⣷⡄
                ⢸⣿⣿ ⠙⢿⣿⣦⡀
                ⠘⣿⣿⡀  ⠻⣿⣿⣦⡀
                 ⣿⣿⡇   ⠈⠻⣿⣷⣶⣦⣤⣄⣀
            ⢀⣠⣴⣾⣿⣿⡿⠇     ⠈⠛⠛⠛⠿⢿⣿⣿⣷⣦⣄
          ⣠⣴⣿⣿⠿⠛⠉            ⠐⠦⣤⣉⠛⠿⣿⣿⣦⣄
        ⣠⣾⣿⡿⠋       ⢀⣀⣀⣤⣤⣤⣀⣀⡀  ⠈⠙⢿⣶⡄⠙⢿⣿⣷⣄
 ⠤⠤⣶⣶⣶⣶⣿⣿⡿⠋     ⣀⣴⣶⣿⣿⣿⡿⠿⠿⠿⢿⣿⣿⣿⣶⣦⣀ ⠙⢧  ⠙⣿⣿⣷⡄
    ⠈⠉⠛⣿⣿⠇   ⢀⣴⣾⣿⡿⠛⠉⠁       ⠈⠉⠛⢿⣿⣷⣦⡀⢀⣤⣾⣿⡿⠋⠁
       ⠘⣿   ⣴⣿⣿⠟⠁               ⠈⠻⣿⣿⣿⣿⠟⠉
        ⠘   ⠙⢿⣿⣷⣦⡀ ⣀⣤⣶⣾⣿⣿⣿⣷⣶⣤⣀    ⠈⠻⠋
              ⠈⠻⢿⣿⣾⣿⡿⠟⠋⠉⠉⠉⠙⠻⢿⣿⣷
                 ⠙⠿⠋         ⠉

       ⣀⣤⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣤⣀
      ⣼⣿⣿⡿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⢿⣿⣿⣧
     ⢰⣿⣿⡏                               ⢹⣿⣿⡆
     ⢸⣿⣿⡇  ⢰⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⣶⡆  ⢸⣿⣿⡇
     ⢸⣿⣿⡇  ⠸⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠿⠇  ⢸⣿⣿⡇
     ⠸⣿⣿⣇                               ⣼⣿⣿⠇
      ⠻⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⣿⠟
       ⠈⠙⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠛⠋⠁
O
}

ready() {   # is everything there?
    for p in gcc gdb ssh; do command -v "$p" >/dev/null 2>&1 || return 1; done
    python3 - >/dev/null 2>&1 <<'P' || return 1
import ctypes, gi
for n, v in (('Gtk', '4.0'), ('GtkSource', '5'), ('Graphene', '1.0')): gi.require_version(n, v)
from gi.repository import Gtk, GtkSource
ctypes.CDLL('libfreetype.so.6')
P
    echo 'int main(void) { return 0; }' | gcc -include stdio.h -x c - -o "$T/try" 2>/dev/null
}

packages() {
    [ ! -e /run/ostree-booted ] || fail "This system does not take packages the usual way (Silverblue, Bazzite and the like). Studio cannot be installed on it like this yet."
    if command -v dnf >/dev/null 2>&1; then set -- dnf install -y python3-gobject gtk4 gtksourceview5 gcc gdb freetype openssh-clients
    elif command -v apt-get >/dev/null 2>&1; then set -- apt-get install -y python3-gi gir1.2-gtk-4.0 gir1.2-gtksource-5 gcc libc6-dev gdb libfreetype6 openssh-client
    elif command -v pacman >/dev/null 2>&1; then set -- pacman -S --needed --noconfirm python-gobject gtk4 gtksourceview5 gcc gdb freetype2 openssh
    elif command -v zypper >/dev/null 2>&1; then set -- zypper --non-interactive install python3-gobject python3-gobject-Gdk typelib-1_0-Gtk-4_0 typelib-1_0-GtkSource-5 gcc gdb libfreetype6 openssh-clients
    else fail "No dnf, apt, pacman or zypper here. Install Python 3 with GObject, GTK 4, GtkSourceView 5, gcc, gdb and FreeType, then run this again."; fi
    say "Some things are missing. This asks for your password:" "  sudo $*" ""
    [ "$1" != apt-get ] || sudo apt-get update
    sudo "$@" || fail "The packages could not be installed. Nothing else was changed."
    ready || fail "Something Studio needs is still missing. It needs GTK 4 and GtkSourceView 5: an older system may not have them."
}

main() {
    own=${1:-}
    if [ -z "$own" ] && [ ! -t 1 ] && [ -z "${O2_STUDIO_QUIET:-}" ] && [ -n "${WAYLAND_DISPLAY:-}${DISPLAY:-}" ]; then window; fi
    trap ended EXIT; trap 'exit 130' INT
    [ -z "$own" ] || printf '\033]11;#050505\007\033]10;#f4f4f3\007\033]0;O²RCA Studio\007\033[2J\033[H\n'
    [ ! -t 1 ] || orca
    [ "$(id -u)" != 0 ] || fail "Run this as yourself, not as root."
    say "" "O²RCA Studio" "MIT licence. https://github.com/S-wave/o2rca-studio" ""
    T=$(mktemp -d)
    ready || packages

    data=${XDG_DATA_HOME:-$HOME/.local/share}; to=$data/o2rca-studio
    [ ! -e "$to" ] || [ -e "$to/studio.py" ] || fail "$to is there already and is not Studio. Move it away first."
    say "Downloading Studio ..."
    get "${O2_STUDIO_FROM:-https://codeload.github.com/S-wave/o2rca-studio/tar.gz/refs/heads/main}" > "$T/studio.tar.gz" || fail "The download did not work."
    mkdir "$T/new"; tar -xzf "$T/studio.tar.gz" -C "$T/new" --strip-components=1
    [ -e "$T/new/studio.py" ] && [ -e "$T/new/LICENSE" ] || fail "The download is not complete."
    mkdir -p "$data/applications" "$HOME/.local/bin"
    [ ! -e "$to" ] || mv "$to" "$T/old"
    mv "$T/new" "$to"

    ln -sf "$to/studio.sh" "$HOME/.local/bin/o2rca-studio"
    [ -e "$HOME/.local/bin/o2" ] || ln -s "$to/o2" "$HOME/.local/bin/o2"   # the phone from a terminal: o2 pair, o2 log, o2 push
    menu=$data/applications/o2rca.studio.desktop   # named like the app, so that its window gets the icon
    if [ -e "$menu" ] && ! grep -qF "$to/" "$menu"; then say "Your menu already starts a Studio of your own: left as it is."
    else cat > "$menu" <<D
[Desktop Entry]
Type=Application
Name=O²RCA Studio
Comment=Draw a form, write C or C#, press F5
Exec="$to/studio.sh"
Icon=$to/icon.svg
Categories=Development;IDE;
StartupWMClass=o2rca.studio
D
    fi
    say "" "Done. O²RCA Studio is in your apps menu." "To remove it: delete $to, ~/.local/bin/o2rca-studio, ~/.local/bin/o2 and $menu"
    [ -n "${O2_STUDIO_QUIET:-}" ] || { setsid nohup "$to/studio.sh" >/dev/null 2>&1 </dev/null & }
    [ -z "$own" ] || sleep 3
}

main "$@"   # the last line: half a download does nothing
