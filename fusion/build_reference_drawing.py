"""Build the conceptual engineering section and printable bill of materials."""
from pathlib import Path
import csv
import re

import matplotlib
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def draw_section():
    matplotlib.rcParams.update({"font.family": "DejaVu Sans", "svg.fonttype": "none"})
    fig = Figure(figsize=(11.7, 8.3))
    section, detail = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.18, 1]})
    fig.patch.set_facecolor("#f7fbfd")
    fig.suptitle("Kwale handpump  |  conceptual vertical section", x=.10, y=.95,
                 ha="left", fontsize=23, color="#132f45", fontweight="bold")
    fig.text(.10,.90,"Afridev reference dimensions in millimetres · shortened schematic · no manufacturing tolerances",
             color="#405c6a",fontsize=10)
    metal, brass, water, edge = "#88a7b3", "#c5a873", "#b6e3eb", "#1f4559"

    def rectangle(ax, left, lower, width, height, fill):
        ax.add_patch(Rectangle((left,lower),width,height,facecolor=fill,edgecolor=edge,lw=1.05))

    rectangle(section,-510,-145,1020,145,"#d1dadd")
    rectangle(section,-110,0,220,750,metal)
    rectangle(section,-135,750,270,220,metal)
    rectangle(section,-400,740,275,46,metal)
    rectangle(section,-180,1000,830,37,metal)
    rectangle(section,-75,-2700,150,2550,"#d6e1e7")
    rectangle(section,-31.5,-2000,63,2000,"#f0e3c8")
    rectangle(section,-31.5,-2700,63,700,brass)
    rectangle(section,-8,-2420,16,3440,metal)
    rectangle(section,-240,-2900,480,130,water)
    section.plot([0,0],[-2950,1100],linestyle="--",color="#226a7c",alpha=.6,lw=.8)
    section.set(xlim=(-565,950),ylim=(-3020,1160),title="Assembled elevation")
    section.set_aspect(.31)
    for label,y,start in [("Lever and pivot",1020,650),("Water outlet",766,130),("Concrete apron",-62,510),
                          ("Rising main, Ø63 OD",-1120,85),("Borehole casing",-1775,75),
                          ("Cylinder liner",-2350,75),("Groundwater zone",-2815,242)]:
        end = max(430,start+85)
        section.plot([start,end-15],[y,y],color=edge,lw=.65)
        section.text(end,y,label,ha="left",va="center",fontsize=8.4,color=edge)

    rectangle(detail,-31.5,-350,6.5,700,brass)
    rectangle(detail,25,-350,6.5,700,brass)
    rectangle(detail,-23.5,-74,47,41,brass)
    rectangle(detail,-24.8,-68,49.6,7,"#52646b")
    rectangle(detail,-24.8,-49,49.6,7,"#52646b")
    rectangle(detail,-8,-33,16,385,metal)
    rectangle(detail,-24,-330,48,25,metal)
    detail.plot([0,0],[-370,370],linestyle="--",color="#226a7c",lw=.75)
    detail.annotate("",xy=(25,270),xytext=(-25,270),
                    arrowprops={"arrowstyle":"<->","color":edge})
    detail.text(0,292,"Ø50 bore",ha="center",color=edge,fontsize=9)
    detail.annotate("",xy=(-56,52),xytext=(-56,-173),
                    arrowprops={"arrowstyle":"<->","color":edge})
    detail.text(-61,-60,"225 max stroke",ha="right",va="center",rotation=90,fontsize=8.5,color=edge)
    for name,y in [("Reciprocating rod",149),("Plunger and seals",-55),("Foot valve",-318)]:
        detail.plot([31.5,55],[y,y],color=edge,lw=.65)
        detail.text(58,y,name,va="center",fontsize=8.7,color=edge)
    detail.set(xlim=(-92,130),ylim=(-390,390),title="Cylinder detail")
    for ax in (section,detail):
        ax.title.set_color("#132f45")
        ax.axis("off")
    fig.text(.10,.06,"Reference: Rural Water Supply Network, Afridev Handpump Specification, Rev 5.",
             color="#405c6a",fontsize=9)
    fig.subplots_adjust(left=.09,right=.94,bottom=.11,top=.82,wspace=.15)
    fig.savefig(DOCS / "mechanical-section.svg")


def write_bom():
    lines = (DOCS / "MECHANICAL.md").read_text(encoding="utf-8").splitlines()
    rows = [[value.strip() for value in line.strip().strip("|").split("|")]
            for line in lines if line.startswith("|") and not re.fullmatch(r"[|\s-]+", line)]
    with (DOCS / "bill-of-materials.csv").open("w", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerows(rows)


if __name__ == "__main__":
    draw_section()
    write_bom()
