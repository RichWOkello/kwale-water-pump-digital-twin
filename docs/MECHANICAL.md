# Mechanical specification and bill of materials

The reference geometry uses a 50 mm cylinder bore, 225 mm maximum stroke and 63 mm rising-main outer diameter. Remaining dimensions are illustrative and downhole lengths are shortened for display. The model has no structural tolerances, sanitary fit assessment, fatigue analysis or manufacturing approval. [RWSN Afridev specification](https://rural-water-supply.net/en/resources/318)

| Assembly | Element | Quantity | Geometry or material intent |
| --- | --- | ---: | --- |
| Fixed | Foundation | 1 | Ø1,000 mm × 150 mm conceptual concrete apron |
| Fixed | Stand and housing | 2 | Ø220 and 265 mm, galvanized steel intent |
| Fixed | Water outlet | 1 | Ø64 mm OD, Ø48 mm ID, 175 mm length |
| Handle | Lever and grip envelope | 1 | 830 mm displayed span |
| Fixed | Pivot pin and bushes | 3 | Ø28 mm pin and two Ø49 mm bushes |
| Moving | Clevis envelope | 1 | Ø40 mm with rod passage |
| Moving | Pump rod | 1 | Ø16 mm × 3,404 mm display length |
| Fixed | Rising main | 1 | Ø63 mm OD, Ø52 mm assumed ID and 2,000 mm length |
| Fixed | Borehole casing | 1 | Ø150 mm OD × 2,550 mm |
| Fixed | Cylinder liner | 1 | Ø50 mm bore × 700 mm display length |
| Moving | Plunger, seals and plunger valve | 4 | Brass concept, two elastomer rings and valve |
| Fixed | Foot valve | 1 | Ø48 mm conceptual envelope |
| Fixed | Reservoir | 1 | Display volume under casing |

The native design groups fixed geometry, the reciprocating rod-and-plunger assembly and the handle. The handle rotates about Y and the rod slides along Z. The linearized link approximates 90 mm of rod movement per 30° rotation near the neutral position. Slide limits are initialized from the reference stroke. Bore, pipe OD, rod diameter and selected lengths are Fusion expressions. The browser uses an arcsine relationship for the rendered handle and piston.

The F3D preserves the feature timeline, joints, motion link and a borehole centreline section analysis. Enable it in the Fusion Analysis browser. The STEP represents assembled geometry. The browser provides exploded and sectioned views. The independent GLB mesh and section drawing support quick inspection.

[Native Fusion section](screenshots/fusion-section.png) · [Reference section drawing](mechanical-section.svg) · [Bill of materials CSV](bill-of-materials.csv)

The [Fusion site model](FUSION_SITE.md) adds measured Mabovo Mrima surface terrain, a ground cutaway, and a native pump-cycle water visualization to the mechanism.
