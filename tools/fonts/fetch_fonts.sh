#!/bin/sh
# Download the font sources of the project identities from google/fonts (SIL Open Font License).
# Usage: tools/fonts/fetch_fonts.sh DOWNLOAD_DIR
# Then:  python3 tools/fonts/build_fonts.py DOWNLOAD_DIR standards/fonts
set -eu
out="${1:?usage: fetch_fonts.sh DOWNLOAD_DIR}"
base="https://raw.githubusercontent.com/google/fonts/main/ofl"
get() { # folder file
    mkdir -p "$out/$1"
    [ -f "$out/$1/$2" ] || curl -sSfL -o "$out/$1/$2" "$base/$1/$(printf '%s' "$2" | sed 's/\[/%5B/g; s/\]/%5D/g')"
}
for folder in cormorantgaramond sourcesans3 bricolagegrotesque worksans barlowcondensed barlow spacegrotesk \
              inter playfairdisplay ibmplexsans archivo; do
    get "$folder" OFL.txt
done
get cormorantgaramond 'CormorantGaramond[wght].ttf'
get sourcesans3 'SourceSans3[wght].ttf'
get bricolagegrotesque 'BricolageGrotesque[opsz,wdth,wght].ttf'
get worksans 'WorkSans[wght].ttf'
get barlowcondensed BarlowCondensed-Regular.ttf
get barlowcondensed BarlowCondensed-Bold.ttf
get barlow Barlow-Regular.ttf
get barlow Barlow-Bold.ttf
get spacegrotesk 'SpaceGrotesk[wght].ttf'
get inter 'Inter[opsz,wght].ttf'
get playfairdisplay 'PlayfairDisplay[wght].ttf'
get ibmplexsans 'IBMPlexSans[wdth,wght].ttf'
get archivo 'Archivo[wdth,wght].ttf'
echo "fonts downloaded to $out"
