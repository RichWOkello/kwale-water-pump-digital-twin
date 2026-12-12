"""Create the local portfolio presentation from verified project outputs."""
from datetime import datetime, timezone
from pathlib import Path
import json

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_DATA_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT = Path.cwd()
DOCS = ROOT / "docs"
IMG = DOCS / "screenshots"
data = json.loads((ROOT / "outputs/metrics.json").read_text())
quality = json.loads((ROOT / "outputs/data_quality.json").read_text())
presentation = Presentation()
presentation.slide_width = Inches(13.3333)
presentation.slide_height = Inches(7.5)
properties = presentation.core_properties
properties.title = "Kwale Water Pump Digital Twin"
properties.subject = "Historical monitoring and Afridev engineering laboratories"
properties.comments = ""
properties.last_modified_by = ""
properties.created = properties.modified = datetime.now(timezone.utc)
FONT = "Arial"
NAVY, TEAL, PAPER, LIGHT, MUTED = "102F45", "086E7B", "F5FAFC", "DBECF1", "3F5F6D"


def rgb(color):
    return RGBColor.from_string(color)


def rect(slide, x, y, w, h, color):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(color)
    shape.line.fill.background()
    return shape


def text(slide, message, x, y, w, h, size, color=NAVY, bold=False, role="Body"):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    shape.name = role
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.TOP
    paragraph = frame.paragraphs[0]
    paragraph.text = message
    paragraph.font.name = FONT
    paragraph.font.size = Pt(size)
    paragraph.font.bold = bold
    paragraph.font.color.rgb = rgb(color)
    return shape


def photo(slide, name, x, y, w, h):
    file = IMG / name
    with Image.open(file) as image:
        width, height = image.size
    scale = min(w / width, h / height)
    width, height = width * scale, height * scale
    slide.shapes.add_picture(str(file), Inches(x+(w-width)/2), Inches(y+(h-height)/2),
                             Inches(width), Inches(height))


def notes(slide, body):
    slide.notes_slide.notes_text_frame.text = body


def page(title, subtitle):
    slide = presentation.slides.add_slide(presentation.slide_layouts[6])
    rect(slide,0,0,13.34,7.5,PAPER)
    rect(slide,.62,.45,.84,.07,TEAL)
    text(slide,title,.62,.7,12.1,.58,33,bold=True,role="Title")
    text(slide,subtitle,.64,1.39,12.0,.44,17,MUTED,role="Subtitle")
    return slide


def callout(slide, caption, value, x, y, w):
    rect(slide,x,y,w,1.18,LIGHT)
    text(slide,value,x+.17,y+.13,w-.34,.47,29,TEAL,True)
    text(slide,caption,x+.17,y+.70,w-.34,.32,16,MUTED)


cover = presentation.slides.add_slide(presentation.slide_layouts[6])
rect(cover,0,0,13.34,7.5,NAVY)
rect(cover,.65,1.28,.92,.07,"71CED0")
text(cover,"Kwale water pump\ndigital twin",.65,1.64,6.15,2.08,45,"FFFFFF",True,"Title")
text(cover,"Historical monitoring and Afridev engineering laboratories",
     .69,4.12,5.35,1.02,22,"C5E5EB",False,"Subtitle")
photo(cover,"twin-exterior.png",6.57,1.3,6.13,4.92)
notes(cover,"The exterior scene is illustrative. Afridev geometry reference: https://rural-water-supply.net/en/resources/318")

slide = page("Reporting coverage bounds the analysis","Publisher records, Kwale County, 2014–2015")
callout(slide,"Mapped pump locations",f"{quality['valid_location_rows']:,}",.65,2.05,3.85)
callout(slide,"Reported weekly values",f"{quality['observed']:,}",4.73,2.05,3.85)
callout(slide,"Missing pump-week slots",f"{quality['missing_grid_slots']:,}",8.81,2.05,3.85)
photo(slide,"dashboard.png",.65,3.42,6.95,3.60)
text(slide,"Every reported zero remains a measurement.",7.78,4.03,4.35,.9,24,TEAL,True)
text(slide,"The reporting cohort changes by week. Network medians describe pumps with available readings.",
     7.8,5.23,4.5,1.2,19,MUTED)
notes(slide,"Source: https://github.com/openwashdata/waterpumpkwale . The source estimates ±20% accuracy. Volume units and ISO week alignment are unspecified.")

slide = page("Persistence won the chronological selection","2015 holdout MAE in source units, 7,128 eligible weekly observations")
ranking = sorted(data["test_metrics"].items(), key=lambda item:item[1]["MAE"], reverse=True)
labels = {"persistence":"Persistence","historical_mean":"Historical mean","linear_regression":"Linear regression",
          "random_forest":"Random Forest","gradient_boosting":"Gradient boosting","xgboost":"XGBoost"}
chart_data = CategoryChartData()
chart_data.categories = [labels[name] for name, _ in ranking]
chart_data.add_series("Holdout MAE", [round(record["MAE"]) for _, record in ranking])
chart = slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(.68), Inches(2.08),
                              Inches(7.42), Inches(4.46), chart_data).chart
chart.has_title = False
chart.has_legend = False
chart.value_axis.minimum_scale = 0
chart.value_axis.maximum_scale = 4650
chart.value_axis.major_unit = 1000
for axis in (chart.value_axis,chart.category_axis):
    axis.tick_labels.font.name = FONT
    axis.tick_labels.font.size = Pt(13)
    axis.major_tick_mark = XL_TICK_MARK.NONE
chart.plots[0].has_data_labels = True
chart.plots[0].data_labels.position = XL_DATA_LABEL_POSITION.OUTSIDE_END
chart.plots[0].data_labels.font.name = FONT
chart.plots[0].data_labels.font.size = Pt(12)
chart.plots[0].data_labels.number_format = "#,##0"
for point, (name, _) in zip(chart.series[0].points, ranking):
    point.format.fill.solid()
    point.format.fill.fore_color.rgb = rgb(TEAL if name == "persistence" else "6B9AAE")
callout(slide,"Selected-model MAE", "3,014",8.52,2.24,3.92)
callout(slide,"Observed interval coverage", "81.4%",8.52,3.68,3.92)
text(slide,"Random Forest led the holdout by MAE. The model choice stayed fixed after the 2014 selection.",
     8.54,5.18,3.92,1.37,17,MUTED)
notes(slide,"Source: outputs/metrics.json. Fit slots 1–36. Choose and calibrate on slots 37–52. Hold out slots 53–104. Coverage is assessed against a nominal 90% calibration target.")

slide = page("The simulated pump exposes its water path","Conceptual assembly, hydraulic load and linkage verification")
photo(slide,"twin-cutaway.png",.64,2.0,7.44,4.76)
text(slide,"50 mm cylinder bore\n225 mm maximum stroke",8.19,2.26,4.40,1.12,24,TEAL,True)
text(slide,"The native model links the handle pivot to the vertical rod guide. "
     "A 10° move produced 30 mm of rod travel in Fusion.",
     8.20,3.77,4.15,1.70,19)
text(slide,"The hydraulic lab includes pressure, losses, leakage and estimated input work.",
     8.2,5.61,4.1,1.1,17,MUTED)
notes(slide,"Reference dimensions: https://rural-water-supply.net/en/resources/318 . Native joint verification and engineering assumptions are documented in docs/MECHANICAL.md and docs/TESTING.md.")

slide = page("The control lab isolates motor behaviour","A hypothetical actuator model for teaching")
for j,(title,body) in enumerate([
    ("Step response","Compare rate tracking from an open-loop command and a PID controller."),
    ("Saturation","Set a duty limit and inspect integrator recovery with back-calculation."),
    ("Disturbance","Apply a load step and compare the achieved rate and estimated energy."),
]):
    x=.68+4.11*j
    rect(slide,x,2.45,3.82,2.72,LIGHT)
    text(slide,title,x+.24,2.72,3.27,.53,23,TEAL,True)
    text(slide,body,x+.24,3.48,3.26,1.38,18)
text(slide,"Plant model  dx/dt = (−x + 55u − d) / 0.85",.72,5.69,11.9,.68,23,NAVY,True)
notes(slide,"Source: engineering.py and docs/ENGINEERING.md. Gains, duty-to-rate scale and time constant are illustrative and uncalibrated.")

slide = page("Review flags guide follow-up","Production deviations and simulated fault scenarios serve distinct decisions")
text(slide,"Field review",.69,2.18,5.72,.57,25,TEAL,True)
text(slide,"Rolling statistics and Isolation Forest find unusually high or low reports. "
     "A site review considers demand, sensor operation and access.",
     .71,3.04,5.35,1.73,22)
text(slide,"Engineering comparison",6.88,2.18,5.72,.57,25,TEAL,True)
text(slide,"Compare discharge, force and pressure under example leakage, friction and lift changes.",
     6.9,3.04,5.35,1.73,22)
rect(slide,.72,5.06,11.88,1.03,LIGHT)
text(slide,"Next evidence to obtain: aligned BGS files and independently confirmed maintenance records.",
     .95,5.34,11.35,.49,19)
notes(slide,"BGS catalogue: https://doi.org/10.5285/2a7ed1a6-4749-457b-86a3-e876d849338d . The accession service did not supply the archive during acquisition.")

presentation.save(DOCS / "Kwale Water Pump Digital Twin.pptx")
print(f"{len(presentation.slides)} slides generated")
