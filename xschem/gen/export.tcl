# Export one schematic to SVG (white background), run under Xvfb:
#   SCH=<file.sch> OUT=<file.svg> W=<px> H=<px> xvfb-run -a xschem --script xschem/gen/export.tcl
update
set dark_colorscheme 0
xschem build_colors
xschem load $::env(SCH)
xschem zoom_full
update
xschem print svg $::env(OUT) $::env(W) $::env(H)
exit
