# Fonts

The fonts of the project identities (decision P16), cut by `tools/fonts/build_fonts.py` from the
google/fonts sources (decision P20). Every family is under the SIL Open Font License 1.1: its `OFL.txt` is
in its folder.

| Family | Styles | Used by |
|---|---|---|
| Cormorant Garamond | Regular (500), Bold (700) | Plaza of shade (headings) |
| Source Sans 3 | Regular, Bold | Plaza of shade (text) |
| Bricolage Grotesque | Regular, Bold (800) | Bay baths (headings) |
| Work Sans | Regular, Bold (600) | Bay baths (text) |
| Barlow Condensed | Regular, Bold | The station returns (headings) |
| Barlow | Regular, Bold | The station returns (text) |
| Space Grotesk | Regular, Bold | Vertical neighbourhood (headings) |
| Inter | Regular, Bold (600) | Vertical neighbourhood (text) |
| Playfair Display | Regular, Bold | Open house (headings) |
| IBM Plex Sans | Regular, Bold (600) | Open house (text) |
| Archivo Expanded | Regular (500), Bold (800) | Open water (headings) |
| Archivo | Regular, Bold | Open water (text) |

Rebuild:

```sh
tools/fonts/fetch_fonts.sh ~/poc-downloads/gfonts
python -I tools/fonts/build_fonts.py ~/poc-downloads/gfonts standards/fonts   # needs fontTools
```
