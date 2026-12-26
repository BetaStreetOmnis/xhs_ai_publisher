#!/bin/bash
# On a tag, build and notarize with a temporary keychain on a hosted Mac.
set -euo pipefail
output="${1:?output directory required}"
if [[ "${RELEASE_BUILD:-false}" != true ]]; then
    unset MAC_SIGN_IDENTITY
    exec python scripts/build_macos.py --output-dir "$output"
fi
: "${MAC_CERT_P12_BASE64:?Missing Developer ID certificate}" "${MAC_CERT_PASSWORD:?}"
: "${APPLE_API_KEY_BASE64:?Missing notarization key}" "${APPLE_KEY_ID:?}" "${APPLE_ISSUER_ID:?}"
: "${MAC_SIGN_IDENTITY:?Missing Developer ID Application identity}"
[[ "$MAC_SIGN_IDENTITY" == "Developer ID Application: "* ]] || exit 1
[[ "${GITHUB_ACTIONS:-}" == true && "${GITHUB_REF_TYPE:-}" == tag ]] || {
    echo "Use the protected tag workflow for production signing." >&2
    exit 1
}
umask 077
tmp=$(mktemp -d)
keychain="$tmp/build.keychain-db"
password=$(openssl rand -hex 32)
original=()
while IFS= read -r item; do
    original+=("$item")
done < <(security list-keychains -d user | sed -E 's/^[[:space:]]*"//;s/"$//')
cleanup() {
    security list-keychains -d user -s "${original[@]}" || true
    security delete-keychain "$keychain" || true
    rm -rf "$tmp"
}
trap cleanup EXIT
security create-keychain -p "$password" "$keychain"
security set-keychain-settings -lut 14400 "$keychain"
security unlock-keychain -p "$password" "$keychain"
printf '%s' "$MAC_CERT_P12_BASE64" | base64 -D > "$tmp/sign.p12"
security import "$tmp/sign.p12" -k "$keychain" -P "$MAC_CERT_PASSWORD" -T /usr/bin/codesign
security set-key-partition-list -S apple-tool:,apple: -s -k "$password" "$keychain" >/dev/null
security list-keychains -d user -s "$keychain" "${original[@]}"
key="$tmp/AuthKey_${APPLE_KEY_ID}.p8"
printf '%s' "$APPLE_API_KEY_BASE64" | base64 -D > "$key"
unset MAC_CERT_PASSWORD MAC_CERT_P12_BASE64 APPLE_API_KEY_BASE64
python scripts/build_macos.py --output-dir "$output"
app="$output/XHS-AI-Publisher.app"
ditto -c -k --keepParent "$app" "$tmp/notarize.zip"
xcrun notarytool submit "$tmp/notarize.zip" --key "$key" --key-id "$APPLE_KEY_ID" \
    --issuer "$APPLE_ISSUER_ID" --wait --output-format json > "$tmp/status.json"
python -c 'import json,sys; r=json.load(open(sys.argv[1])); print(r["id"],r["status"]); sys.exit(r["status"]!="Accepted")' "$tmp/status.json"
xcrun stapler staple "$app"
xcrun stapler validate "$app"
spctl --assess --type execute --verbose "$app"
