"""Write the artwork brief for each native premium dock, without editing images."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
roster=json.loads((HERE/'roster.json').read_bytes())['themes']
base=('Use case: stylized-concept. Asset type: finished production transparent PNG dock artwork for a premium game interface. '
      'Create ONE continuous, cohesive, sculptural horizontal dock object. This is the actual finished UI texture, NOT a screenshot, mockup, concept sheet or assortment. '
      'The WHOLE LENGTH must be richly designed from the same theme materials: intertwining carved structures, sculpted layers, inlaid material, and beautifully connected flowing edges. '
      'The left, middle and right organically grow into one another. Give the upper AND lower edge distinctive illustrated silhouettes across the entire length, with small integrated details along the middle, not only at the ends. '
      'Keep a broad central usable lane for separately drawn live dock buttons, but make its material and outline part of the sculpted object. '
      'No generic rectangular panel, no rounded rectangle, no empty plain center box, no straight box border with separate decorative end pieces pasted on. '
      'No separate icons, buttons, circular sockets, compartments, text, letters, numbers, logos or watermark; the viewer draws a variable number of buttons over the continuous central lane. '
      'Keep end flourishes compact, continuous with the structure, and contained within the outer 12 percent at either end. '
      'Front view orthographic, elegant extremely wide horizontal object about 7:1 in actual object proportions, fully visible with small clear alpha margins, centered as a narrow horizontal strip in a wide transparent image. '
      'Materials must look crisp, tactile and premium, with relief, depth, sharp cutout edges, controlled highlights, no haze or blur. True transparent background surrounding the whole organic silhouette, including cutouts. '
      'Designed to remain recognizable as a material structure when rotated for a vertical tool rail; avoid a freestanding landscape, standing characters, mugs or other upright scenery. '
      'Theme art direction: ')
rows=[]
for theme in roster:
    rows.append(dict(id=theme['id'],name=theme['name'],prompt=base+theme['direction'],
        tool='built-in image_gen',target=f"source/indra/newview/skins/default/textures/aurexa/native-premium-v1/{theme['id']}-dock-v3.png"))
(HERE/'integrated-dock-prompts.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
print(f'Prepared {len(rows)} continuous dock artwork briefs.')
