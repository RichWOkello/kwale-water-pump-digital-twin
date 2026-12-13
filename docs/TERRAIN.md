# Kwale terrain and surface materials

The measured-terrain view uses public elevations around four pump coordinates from the openwashdata Kwale location table. The selected sites are Mabovo Mrima, Gazi Primary School, Mwisho wa Shamba and Mwachitsozi. The model uses a 65 × 65 grid with 30 m spacing, covering 1.92 km by 1.92 km centred on each coordinate. North is at the top of the source grid. The regional mesh preserves the same scale for horizontal distance and vertical relief.

`build_terrain.py` reads the original Mapzen/Tilezen `S05E039` Skadi HGT tile from the AWS Terrain Tiles archive. The raster contains 3,601 × 3,601 signed 16-bit elevation samples at one arc-second spacing. The script resamples to a local metre grid by bilinear interpolation, checks for voids and stores the source URL and SHA-256 in `web/terrain-data.js`. CSV exports use distances from the pump coordinate and source-derived elevation in metres. Decimal storage preserves interpolation without claiming decimetre accuracy. [AWS Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) · [Mapzen format specification](https://github.com/tilezen/joerd/blob/master/docs/formats.md) · [Terrain data attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) · [Kwale pump coordinates](https://github.com/openwashdata/waterpumpkwale)

| Pump | Approximate grid-centre elevation | Elevation range in 1.92 km tile |
| --- | ---: | ---: |
| Mabovo Mrima | 60 m | 30–297 m |
| Gazi Primary School | 19 m | −1–27 m |
| Mwisho wa Shamba | 25 m | 6–34 m |
| Mwachitsozi | 25 m | 12–32 m |

The close-up assembly displays a small interpolated portion of the same terrain around the published coordinate. The renderer places a conceptual pump and apron at that point and uses illustrated vegetation. In the cutaway, irregular soil contacts indicate the schematic layers and the water-level label follows the water surface inside the casing. The elevation tile cannot resolve a pump apron, vegetation at the exact site, subsurface materials, water-table depth or surveyed grades. Near-zero coastal elevations should be interpreted at the accuracy of the underlying raster.

The ground and concrete use diffuse and normal textures, resized from Poly Haven’s CC0 assets. The materials add surface detail to the conceptual close-up and are not maps of the actual groundcover. [Red Laterite Soil Stones](https://polyhaven.com/a/red_laterite_soil_stones) · [Granular Concrete](https://polyhaven.com/a/granular_concrete) · [Poly Haven licence](https://polyhaven.com/license)

Run `python build_terrain.py` in the project environment to rebuild both browser bundles. The script caches source downloads in `data/raw/terrain/`. The processed grids and texture bundle are checked into the repository so both hosted editions work without fetching external tiles at runtime.
