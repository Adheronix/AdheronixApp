"""Generate the existing ID23 marker as an exactly sized local printable SVG."""
import argparse
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    import cv2
    image=cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50),23,60)
    rectangles=[]
    for row in range(6):
        for col in range(6):
            if image[row*10+5,col*10+5]==0:
                rectangles.append(f'<rect x="{20+col*20}" y="{20+row*20}" width="20" height="20"/>')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text('''<svg xmlns="http://www.w3.org/2000/svg" width="160mm" height="190mm" viewBox="0 0 160 190">
<rect width="160" height="190" fill="white"/>
<g fill="black" shape-rendering="crispEdges">'''+''.join(rectangles)+'''</g>
<g font-family="sans-serif" fill="black" text-anchor="middle">
<text x="80" y="153" font-size="5">Bed 1 · ArUco 4x4_50 · ID 23</text>
<text x="80" y="162" font-size="4">Print at 100%. Black square must measure 120 mm.</text>
<text x="80" y="184" font-size="4">Reference line: 100 mm</text></g>
<path d="M30 175H130M30 172V178M130 172V178" fill="none" stroke="black" stroke-width=".4"/>
</svg>\n''')


if __name__=='__main__': main()
