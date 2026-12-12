/* global KWALE_TERRAIN */
"use strict";
(function terrainProfile() {
  const terrain = globalThis.KWALE_TERRAIN;
  const id = name => document.getElementById(name);
  const siteSelector = id("terrain-site");
  const chart = id("profile-graph");
  if (!terrain?.sites?.length) {
    id("profile-summary").textContent = "The elevation bundle could not be loaded.";
    siteSelector.disabled = id("profile-axis").disabled = id("profile-download").disabled = true;
    return;
  }
  const {size, step, sites} = terrain;
  const half = (size - 1) / 2;
  sites.forEach(site => siteSelector.add(new Option(`${site.name} · ${site.id}`, site.id)));
  const current = () => sites.find(site => site.id === siteSelector.value) || sites[0];
  const elevation = (site, east, south) => {
    const col = Math.max(0, Math.min(size - 1, east / step + half));
    const row = Math.max(0, Math.min(size - 1, south / step + half));
    const a = Math.min(size - 2, Math.floor(row)), b = Math.min(size - 2, Math.floor(col));
    const u = col - b, v = row - a;
    const h = (i, j) => site.height[i * size + j] / 10;
    return (1-v) * ((1-u)*h(a,b) + u*h(a,b+1)) + v * ((1-u)*h(a+1,b) + u*h(a+1,b+1));
  };
  globalThis.KwaleRelief = {current, elevation, size, step, half};
  const namespace = "http://www.w3.org/2000/svg";
  const node = (tag, attrs, content) => {
    const element = document.createElementNS(namespace, tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, value);
    if (content !== undefined) element.textContent = content;
    chart.append(element);
    return element;
  };
  function profile() {
    const site = current(), north = id("profile-axis").value === "north";
    return Array.from({length:size}, (_, index) => {
      const distance = (index - half) * step;
      return [distance, north ? 0 : distance, north ? distance : 0,
        site.height[north ? (size - index - 1) * size + half : half * size + index] / 10];
    });
  }
  function draw() {
    const site = current(), rows = profile();
    const axis = id("profile-axis").value === "north" ? "South–north" : "West–east";
    id("terrain-location").textContent = `${site.lat.toFixed(5)}°, ${site.lon.toFixed(5)}° · ${Math.round(site.center / 10)} m at pump`;
    id("profile-summary").textContent = `${site.name} · ${axis} section · ${rows.length} samples at ${step} m spacing`;
    chart.replaceChildren();
    chart.setAttribute("aria-label", `${axis} elevation profile through ${site.name}, pump elevation about ${Math.round(site.center / 10)} metres.`);
    const values = rows.map(row => row[3]);
    const min = Math.min(...values), max = Math.max(...values);
    const labelStep = Math.max(2, 10 ** Math.floor(Math.log10(Math.max(1, (max-min)/3))));
    const floor = Math.floor((min-1)/labelStep)*labelStep;
    const ceil = Math.ceil((max+1)/labelStep)*labelStep;
    const left = 65, right = 729, top = 29, base = 189;
    const x = t => left + (right-left) * (t+half*step)/(2*half*step);
    const y = value => base - (base-top) * (value-floor)/(ceil-floor);
    const line = (d, stroke, width=1) => node("path", {d, stroke, fill:"none", "stroke-width":width});
    const text = (content, px, py, anchor="middle") => node("text", {x:px,y:py,
      "text-anchor":anchor, fill:"#38596a", "font-size":13}, content);
    for (let tick = 0; tick <= 4; tick++) {
      const value = floor + (ceil-floor) * tick / 4;
      line(`M${left} ${y(value)}H${right}`, "#cddfe6");
      text(value.toLocaleString("en", {maximumFractionDigits:1}), left-9, y(value)+4, "end");
    }
    const sample = rows.map(([distance,,,height]) => `${x(distance)} ${y(height)}`).join("L");
    node("path", {d:`M${left} ${base}L${sample}L${right} ${base}Z`, fill:"#d4ebe6"});
    line(`M${sample}`, "#087c72", 2.6);
    const centre = x(0), marker = y(site.center/10);
    node("path", {d:`M${centre} ${top}V${base}`, stroke:"#9d5625", "stroke-dasharray":"5 4"});
    node("circle", {cx:centre,cy:marker,r:5,fill:"#9d5625",stroke:"white","stroke-width":2});
    text("Elevation (m)", left, 15, "start");
    text(`Pump · ${Math.round(site.center/10)} m`, centre+9, 15, "start");
    text(`−${half*step} m`, left, 216);
    text("0 m", centre, 216);
    text(`+${half*step} m`, right, 216);
  }
  id("profile-download").onclick = () => {
    const csv = ["distance_from_pump_m,east_offset_m,north_offset_m,elevation_m",
      ...profile().map(row => row.join(","))].join("\n");
    const url = URL.createObjectURL(new Blob([csv], {type:"text/csv"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = `${current().id.replaceAll("/", "-")}-${id("profile-axis").value}-profile.csv`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };
  siteSelector.addEventListener("change", draw);
  id("profile-axis").addEventListener("change", draw);
  draw();
})();
