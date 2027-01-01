#!/bin/bash
# Repackage an already verified macOS archive without modifying its signed bundle.
set -euo pipefail
arch=${1:?use arm64 or x64}
case "$arch" in
  arm64) cpu=arm64 ;;
  x64) cpu=x86_64 ;;
  *) exit 2 ;;
esac
input=${2:?path to release candidate tar.gz}
out=${3:?output directory}
root=$(cd "$(dirname "$0")/.." && pwd)
version=$(cd "$root" && python3 -c "from src.version import __version__; print(__version__)")
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+-rc\.[0-9]+$ ]]
mkdir -p "$out"
target="$out/Little-Monk-$version-macos-$arch.dmg"
test ! -e "$target"
temp=$(mktemp -d)
mounted=false
cleanup() {
  if $mounted; then hdiutil detach "$temp/mount" || return 1; fi
  /bin/rm -rf "$temp"
}
trap cleanup EXIT
mkdir "$temp"/{image,mount,extracted,Applications}
tar -xzf "$input" -C "$temp/extracted"
bundle="$temp/image/小和尚.app"
mv "$temp/extracted/XHS-AI-Publisher.app" "$bundle"
codesign --verify --strict --deep "$bundle"
lipo "$bundle/Contents/MacOS/XHS-AI-Publisher" -verify_arch "$cpu"
test "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleVersion' "$bundle/Contents/Info.plist")" = "${version/-rc./fc}"
ln -s /Applications "$temp/image/Applications"
hdiutil create -quiet -fs HFS+ -volname "Little Monk $arch" -srcfolder "$temp/image" -format UDZO "$temp/preview.dmg"
hdiutil verify "$temp/preview.dmg"
hdiutil attach -readonly -nobrowse -noautoopen -mountpoint "$temp/mount" "$temp/preview.dmg"
mounted=true
test "$(readlink "$temp/mount/Applications")" = /Applications
ditto "$temp/mount/小和尚.app" "$temp/Applications/小和尚.app"
hdiutil detach "$temp/mount"
mounted=false
installed="$temp/Applications/小和尚.app"
codesign --verify --deep --strict "$installed"
XHS_DATA_DIR="$temp/试用数据" QT_QPA_PLATFORM=offscreen /usr/bin/arch "-$cpu" "$installed/Contents/MacOS/XHS-AI-Publisher" --smoke-test
mv "$temp/preview.dmg" "$target"
shasum -a 256 "$target"
