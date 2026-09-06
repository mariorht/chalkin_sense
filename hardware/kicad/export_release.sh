#!/bin/bash
# Export determinista de fabricacion/documentacion Chalkin Sense rev0.4 (PCB pelada JLCPCB).
# Uso: ./export_release.sh   (desde hardware/kicad/)
# Requiere kicad-cli 9.x. Lee el estado GUARDADO en disco (guarda en KiCad antes).
set -u
cd "$(dirname "$0")/chalkin_sense" || exit 1
P=chalkin_sense
OUT=output
LAYERS_JLC="F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts"
LAYERS_TOP="F.Cu,F.Silkscreen,Edge.Cuts"
LAYERS_BOT="B.Cu,B.Silkscreen,Edge.Cuts"

echo "== ERC"
kicad-cli sch erc --output $OUT/reports/erc_report.json --format json --units mm \
  --severity-warning --severity-error $P.kicad_sch

echo "== DRC"
kicad-cli pcb drc --output $OUT/reports/drc_report.json --format json --units mm \
  --severity-warning --severity-error --refill-zones --schematic-parity $P.kicad_pcb

echo "== Schematic PDF + SVG"
kicad-cli sch export pdf --output $OUT/docs/schematic.pdf $P.kicad_sch
kicad-cli sch export svg --output $OUT/images/sch_svg $P.kicad_sch
cp $OUT/images/sch_svg/*.svg $OUT/images/chalkin_sense.svg
rm -rf $OUT/images/sch_svg

echo "== BOMs"
kicad-cli sch export bom --format-preset CSV --output $OUT/jlcpcb/bom.csv $P.kicad_sch
kicad-cli sch export bom --output $OUT/docs/components.csv \
  --fields Reference,Value,Footprint,Datasheet,DNP,EXCLUDE_FROM_BOM,EXCLUDE_FROM_BOARD \
  --labels Reference,Value,Footprint,Datasheet,DNP,ExcludeFromBOM,ExcludeFromBoard \
  --sort-field Reference $P.kicad_sch

echo "== Netlist"
kicad-cli sch export netlist --format kicadxml --output $OUT/netlist/netlist.xml $P.kicad_sch

echo "== Gerbers + drill"
kicad-cli pcb export gerbers --output $OUT/gerber --layers "$LAYERS_JLC" \
  --precision 5 --subtract-soldermask $P.kicad_pcb
kicad-cli pcb export drill --output $OUT/gerber --format excellon \
  --drill-origin absolute --excellon-units in --excellon-zeros-format decimal \
  --gerber-precision 5 $P.kicad_pcb

echo "== Positions (raw -> JLC)"
kicad-cli pcb export pos --output $OUT/gerber/positions_raw.csv \
  --format csv --units mm --side both --exclude-dnp --use-drill-file-origin $P.kicad_pcb
python3 /home/mario/.config/opencode/skills/kicad-export/scripts/convert_position.py \
  $OUT/gerber/positions_raw.csv $OUT/jlcpcb/position.csv

echo "== PCB PDFs"
kicad-cli pcb export pdf --output $OUT/docs/pcb_top.pdf \
  --layers "$LAYERS_TOP" --include-border-title --drill-shape-opt 2 $P.kicad_pcb
kicad-cli pcb export pdf --output $OUT/docs/pcb_bottom.pdf \
  --layers "$LAYERS_BOT" --include-border-title --drill-shape-opt 2 $P.kicad_pcb
kicad-cli pcb export pdf --output $OUT/docs/pcb_top_assembly.pdf \
  --layers "$LAYERS_TOP",F.Fab --include-border-title --drill-shape-opt 2 $P.kicad_pcb
kicad-cli pcb export pdf --output $OUT/docs/pcb_bottom_assembly.pdf \
  --layers "$LAYERS_BOT",B.Fab --include-border-title --drill-shape-opt 2 $P.kicad_pcb

echo "== STEP"
kicad-cli pcb export step --output $OUT/step/chalkin_sense.step \
  --force --subst-models --no-dnp $P.kicad_pcb

echo "== Renders + PCB SVG"
kicad-cli pcb render --output $OUT/images/render_top.png --width 1280 --height 720 \
  --background transparent --quality basic --preset follow_pcb_editor --side top $P.kicad_pcb
kicad-cli pcb render --output $OUT/images/render_bottom.png --width 1280 --height 720 \
  --background transparent --quality basic --preset follow_pcb_editor --side bottom $P.kicad_pcb
kicad-cli pcb render --output $OUT/3d/pcb_top.png --width 1920 --height 1080 \
  --background opaque --quality high --preset follow_pcb_editor --side top $P.kicad_pcb
kicad-cli pcb render --output $OUT/3d/pcb_bottom.png --width 1920 --height 1080 \
  --background opaque --quality high --preset follow_pcb_editor --side bottom $P.kicad_pcb
kicad-cli pcb export svg --mode-single --output $OUT/images/pcb_top.svg --layers "$LAYERS_TOP" $P.kicad_pcb
kicad-cli pcb export svg --mode-single --output $OUT/images/pcb_bottom.svg --layers "$LAYERS_BOT" $P.kicad_pcb

echo "== JLCPCB package"
cp $OUT/gerber/$P-F_Cu.gtl $OUT/gerber/$P-B_Cu.gbl \
   $OUT/gerber/$P-F_Mask.gts $OUT/gerber/$P-B_Mask.gbs \
   $OUT/gerber/$P-F_Silkscreen.gto $OUT/gerber/$P-B_Silkscreen.gbo \
   $OUT/gerber/$P-Edge_Cuts.gm1 $OUT/gerber/$P.drl $OUT/jlcpcb/
rm -f $OUT/jlcpcb/ChalkinSense_rev03_JLCPCB.zip
(cd $OUT/jlcpcb && zip -X ChalkinSense_rev04_JLCPCB.zip \
  $P-F_Cu.gtl $P-B_Cu.gbl $P-F_Mask.gts $P-B_Mask.gbs \
  $P-F_Silkscreen.gto $P-B_Silkscreen.gbo $P-Edge_Cuts.gm1 $P.drl \
  bom.csv position.csv)

echo "== Resumen ERC/DRC"
python3 -c "
import json
for f in ['$OUT/reports/erc_report.json', '$OUT/reports/drc_report.json']:
    r = json.load(open(f))
    v = r.get('violations', r.get('sheets', []))
    if isinstance(v, list):
        from collections import Counter
        print(f, Counter((x.get('severity'), x.get('type')) for x in v) or 'LIMPIO')
    else:
        print(f, 'formato no lista; revisar')
"
echo LISTO
