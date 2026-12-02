# The site's fonts, self-hosted (no font CDN): Rubik and JetBrains Mono as Latin
# WOFF2 subsets, Material Symbols Rounded pinned to the design's axes (weight
# 400, grade 0, size 24; FILL stays variable) and later cut to the icons used.
{
    runCommand,
    python3,
    rubik,
    jetbrains-mono,
    material-symbols,
}: let
    py = python3.withPackages (p: [p.fonttools p.brotli]);
    latin = "U+0000-00FF,U+0131,U+0152-0153,U+02C6,U+02DA,U+02DC,U+2000-206F,U+2190-21FF,U+2212,U+2215,U+2248,U+2260-2265";
in
    runCommand "docs-site-fonts" {nativeBuildInputs = [py];} ''
        mkdir -p $out
        sub() { pyftsubset "$1" --unicodes=${latin} --layout-features='*' --flavor=woff2 --output-file="$2"; }
        sub "${rubik}/share/fonts/truetype/Rubik[wght].ttf" $out/rubik.woff2
        sub "${jetbrains-mono}/share/fonts/truetype/JetBrainsMono[wght].ttf" $out/jetbrains-mono.woff2
        fonttools varLib.instancer -q \
          "${material-symbols}/share/fonts/truetype/MaterialSymbolsRounded[FILL,GRAD,opsz,wght].ttf" \
          wght=400 GRAD=0 opsz=24 -o $out/material-symbols.ttf
    ''
