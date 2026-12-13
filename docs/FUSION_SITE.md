# Fusion site model and water visualization

[Download the native Fusion site archive](../fusion/kwale_mabovo_site.f3d)

Open `fusion/kwale_mabovo_site.f3d` in Autodesk Fusion. It opens on the site cutaway, which brings together the pump, a visibly sectioned borehole with water inside the casing, and a discharge path into a collection pail. The original `kwale_pump_concept.f3d` remains available as a compact mechanism-only archive.

Fusion for Personal Use supports up to ten editable documents. If Fusion shows **Read-Only · Document limit has been reached**, use **Manage documents** to make an older saved document read-only, then mark the Kwale design editable. Choose which older design to change based on your own work. [Autodesk’s editable-document guide](https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/How-to-activate-and-deactivate-files-in-Fusion-360-for-personal-use.html)

## Play or switch views

1. Keep the site design open in Fusion. Go to **Utilities → Scripts and Add-Ins → Scripts** and add the repository’s `fusion/KwaleSitePlayback` folder.
2. Run `KwaleSitePlayback` and enter `play` for two pump cycles. The handle drives the linked slider, and the falling jet changes position only during the delivery half of each cycle.
3. Enter `outlet` for a close-up of the jet, `terrain` for the 1.92 km regional surface, or `cutaway` to return to the mechanical and ground section. The saved named views provide the camera positions. The playback script switches visibility as well as the camera.

## Measured terrain and illustrative water

The regional terrain is the true-scale 65 × 65 elevation grid for the published Mabovo Mrima coordinate **−4.47577°, 39.27248°**. Local Z = 0 corresponds to the source-derived **59.5 m** elevation at the pump. Values in the 1.92 km mesh range from **29.6 to 296.5 m**. Fusion X is east and Y is north. The archive carries the source URL and input hash as document attributes. The local surface interpolates the same grid, whose ~30 m spacing cannot resolve the apron or nearby microtopography. [Terrain data and attribution](TERRAIN.md)

The section uses illustrative soil and rock layers with uneven contact surfaces and a compressed downhole length. The saturated layer and water level inside the casing are shown schematically. The animation links a ±30° handle movement to a 180 mm piston stroke. The outlet jet follows a gravity-driven path and narrows as it accelerates, using a nominal flow of 8.48 L/min averaged over the cycle. It visualizes delivery without solving pressures, turbulence, leakage or free-surface flow. Numerical flow simulation would require a separate CFD setup and verified operating inputs. [Autodesk guidance on fluid-flow analysis](https://www.autodesk.com/support/technical/article/caas/sfdcarticles/sfdcarticles/Does-Fusion-360-have-flow-simulation-as-a-simulation-study.html)

To recreate the archive, add and run `fusion/KwaleSite` from the full repository. The generator creates a new design and exports `fusion/kwale_mabovo_site.f3d`. It uses the included terrain bundle and the installed Fusion Appearance Library.

![Fusion site cutaway showing pump, groundwater layer and outlet flow](screenshots/fusion-site-cutaway.png)

![Native Fusion outlet playback through one pump cycle](screenshots/fusion-site-cycle.gif)

[Outlet close-up](screenshots/fusion-site-outlet.png)

![Measured Mabovo Mrima elevation surface in Fusion](screenshots/fusion-site-terrain.png)
