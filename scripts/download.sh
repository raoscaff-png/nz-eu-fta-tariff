#!/bin/sh
# Fetch the agreement from EUR-Lex into source/ and check it.
set -eu
cd "$(dirname "$0")/.."
mkdir -p source
curl -sfL -A "Mozilla/5.0" -o source/OJ_L_202400866_EN.pdf "https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=OJ:L_202400866"
shasum -a 256 -c data/source-files.sha256
