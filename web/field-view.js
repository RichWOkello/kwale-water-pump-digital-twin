"use strict";
(async function fieldView() {
  if (location.protocol === "about:" || location.protocol === "data:") return;
  let data;
  try {
    const response = await fetch("field-data.json");
    if (!response.ok) return;
    data = await response.json();
  } catch { return; }
  const id = name => document.getElementById(name);
  const svg = id("field-plot");
  const dropdown = id("field-pump");
  const mode = id("field-view");
  data.pumps.forEach(pump => dropdown.add(new Option(pump.pumpid + " · " + pump.description, pump.pumpid)));
  id("field").hidden = false;
  id("field-status").textContent =
    data.mode + " · " + data.observed.toLocaleString() + " weekly reports";
  const elem = (name, attrs, label) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", name);
    Object.entries(attrs).forEach(([key, value]) => node.setAttribute(key, value));
    if (label) node.textContent = label;
    return node;
  };
  function draw() {
    svg.replaceChildren();
    const map = mode.value === "map";
    dropdown.hidden = !map;
    id("field-pump-label").hidden = !map;
    const table = map ? data.pumps : data.weekly;
    const x = row => map ? row.long_wgs84 : row.period;
    const y = row => map ? row.lat_wgs84 : row[mode.value === "trend" ? "median" : "reporting"];
    const plotted = table.filter(row => Number.isFinite(x(row)) && Number.isFinite(y(row)));
    if (!plotted.length) return;
    const horizontal = plotted.map(x), vertical = plotted.map(y);
    const minX = Math.min(...horizontal), maxX = Math.max(...horizontal);
    const minY = Math.min(...vertical), maxY = Math.max(...vertical);
    const sx = n => 75 + 705 * (n - minX) / (maxX - minX || 1);
    const sy = n => 230 - 195 * (n - minY) / (maxY - minY || 1);
    for (let step = 0; step <= 4; step += 1) {
      const gx = 75 + 705 * step / 4, gy = 230 - 195 * step / 4;
      svg.append(elem("path", { d: "M75 " + gy + "H780 M" + gx + " 35V230",
        stroke: "#cbdfe8", fill: "none" }));
      svg.append(elem("text", {x: gx, y: 251, "text-anchor": "middle", fill:"#365768"},
        (minX + (maxX - minX) * step / 4).toFixed(map ? 2 : 0)));
      svg.append(elem("text", {x: 68, y: gy + 4, "text-anchor": "end", fill:"#365768"},
        (minY + (maxY - minY) * step / 4).toFixed(map ? 2 : 0)));
    }
    if (map) {
      const selected = plotted.find(pump => pump.pumpid === dropdown.value);
      for (const row of plotted) {
        const point = elem("circle", {cx:sx(x(row)), cy:sy(y(row)), r:3, fill:"#096e8d", opacity:.55});
        point.append(elem("title", {}, row.pumpid + " · " + row.description));
        point.addEventListener("click", () => { dropdown.value = row.pumpid; draw(); });
        svg.append(point);
      }
      if (selected) {
        svg.append(elem("circle", {cx:sx(x(selected)),cy:sy(y(selected)),r:7,
          fill:"none",stroke:"#ad541e","stroke-width":2}));
      }
      id("field-caption").textContent = selected ?
        selected.pumpid + " · WGS84 " + y(selected).toFixed(5) + "°, " + x(selected).toFixed(5) + "°." :
        "Publisher coordinates in WGS84 decimal degrees.";
    } else {
      let last = null;
      for (const row of table) {
        const val = y(row);
        if (Number.isFinite(val)) {
          const next = [sx(x(row)), sy(val)];
          if (last) svg.append(elem("path", {d:"M" + last.join(" ") + "L" + next.join(" "),
            stroke:"#096e8d", "stroke-width":2, fill:"none"}));
          last = next;
        } else last = null;
      }
      id("field-caption").textContent = mode.value === "trend" ?
        "Median of available reports in source units by source week index." :
        "Number of reporting pumps by source week index.";
    }
  }
  mode.addEventListener("change", draw);
  dropdown.addEventListener("change", draw);
  draw();
})();
