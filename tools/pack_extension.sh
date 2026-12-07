#!/bin/bash
# Rebuild frontend/public/sonarhorin-apply.zip from extension/ (run after changing the extension).
set -e
cd "$(dirname "$0")/.."
rm -rf /tmp/sonarhorin-apply && mkdir -p /tmp/sonarhorin-apply
cp -r extension/manifest.json extension/*.js extension/popup.html extension/README.md extension/icons /tmp/sonarhorin-apply/
rm -f frontend/public/sonarhorin-apply.zip
(cd /tmp && zip -qr -X "$OLDPWD/frontend/public/sonarhorin-apply.zip" sonarhorin-apply)
echo "frontend/public/sonarhorin-apply.zip updated"
