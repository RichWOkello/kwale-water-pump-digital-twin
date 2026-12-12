/* global THREE */
"use strict";
(function launchTwin() {
  const id = name => document.getElementById(name);
  const canvas = id("scene");
  const viewport = id("viewport");
  const V = (x, y, z) => new THREE.Vector3(x, y, z);
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({canvas, antialias:true});
  } catch {
    id("phase").textContent = "WebGL unavailable";
    id("scene-note").textContent = "Open the compatibility edition for a Canvas-based simulation.";
    const link = document.createElement("a");
    link.href = "compatibility.html";
    link.textContent = "Open compatibility simulator";
    id("scene-note").append(" ", link);
    return;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, .05, 80);
  const sunlight = new THREE.DirectionalLight(0xfff1d5, 2.5);
  sunlight.position.set(-4, 7, 5);
  sunlight.castShadow = true;
  sunlight.shadow.mapSize.set(1024, 1024);
  sunlight.shadow.camera.left = -5;
  sunlight.shadow.camera.right = 5;
  sunlight.shadow.camera.top = 5;
  sunlight.shadow.camera.bottom = -5;
  sunlight.shadow.bias = -.0004;
  const ambient = new THREE.HemisphereLight(0xeaf6ff, 0x78674a, 2.1);
  scene.add(sunlight, ambient);
  const environment = new THREE.Group();
  const solids = new THREE.Group();
  scene.add(environment, solids);
  let randomState = 42;
  function random() {
    randomState = (1664525 * randomState + 1013904223) >>> 0;
    return randomState / 2 ** 32;
  }
  function texture(base, roughness, repeat) {
    const image = document.createElement("canvas");
    image.width = image.height = 128;
    const context = image.getContext("2d");
    const pixels = context.createImageData(128, 128);
    for (let i = 0; i < pixels.data.length; i += 4) {
      const offset = (random() - .5) * roughness;
      for (let channel = 0; channel < 3; channel++) pixels.data[i + channel] = base[channel] + offset;
      pixels.data[i + 3] = 255;
    }
    context.putImageData(pixels, 0, 0);
    const map = new THREE.CanvasTexture(image);
    map.colorSpace = THREE.SRGBColorSpace;
    map.wrapS = map.wrapT = THREE.RepeatWrapping;
    map.repeat.set(repeat, repeat);
    return map;
  }
  const mat = (color, roughness=.65, metalness=0) =>
    new THREE.MeshStandardMaterial({color, roughness, metalness});
  const steel = mat(0x7799a5, .36, .67);
  const paint = mat(0x327a8f, .43, .48);
  const brass = mat(0xb78b41, .33, .56);
  const pvc = mat(0xf0e7d3);
  const rubber = mat(0x35444b);
  const water = new THREE.MeshStandardMaterial({color:0x35bdec, roughness:.22,
    metalness:.1, transparent:true, opacity:.72, depthWrite:false});
  const concrete = new THREE.MeshStandardMaterial({map:texture([153,157,149], 54, 3), roughness:.94});
  const earth = new THREE.MeshStandardMaterial({map:texture([133,107,66], 64, 11), roughness:1});
  const leaf = mat(0x486a3f), stems = mat(0x62523a);
  const components = new Map();
  function part(name, origin, shell=false) {
    const group = new THREE.Group();
    group.name = name;
    group.position.copy(origin);
    solids.add(group);
    components.set(name, {group, origin, shell});
    id("component").add(new Option(name, name));
    return group;
  }
  function mesh(geometry, material, parent, pos=V(0,0,0)) {
    const object = new THREE.Mesh(geometry, material);
    object.position.copy(pos);
    object.castShadow = true;
    object.receiveShadow = true;
    parent.add(object);
    return object;
  }
  function box(size, material, parent, pos) {
    return mesh(new THREE.BoxGeometry(...size), material, parent, pos);
  }
  function tube(a, b, radius, material, parent, section="solid") {
    const length = a.distanceTo(b);
    const half = section === "half";
    const geometry = new THREE.CylinderGeometry(radius, radius, length, 28, 1,
      section !== "solid", half ? Math.PI / 2 : 0, half ? Math.PI : 2 * Math.PI);
    const object = mesh(geometry, material, parent, a.clone().add(b).multiplyScalar(.5));
    object.quaternion.setFromUnitVectors(V(0,1,0), b.clone().sub(a).normalize());
    return object;
  }
  const slab = part("Concrete apron", V(0,-.075,0));
  box([2.15,.15,1.55], concrete, slab);
  const housing = part("Stand and housing", V(0,0,0), true);
  tube(V(0,0,0), V(0,.8,0), .118, paint, housing);
  box([.42,.24,.26], steel, housing, V(.02,.86,0));
  box([.31,.055,.31], steel, housing, V(0,.02,0));
  const pivot = part("Pivot and bushes", V(.18,1.02,0));
  tube(V(0,0,-.19), V(0,0,.19), .043, steel, pivot);
  [ -.135, .135 ].forEach(z => tube(V(0,0,z-.018),V(0,0,z+.018),.062,brass,pivot));
  const handle = part("Handle", V(.18,1.02,0));
  box([.83,.054,.054], steel, handle, V(.235,0,0));
  tube(V(.48,0,0),V(.70,0,0),.039,rubber,handle);
  const connector = part("Connecting clevis", V(0,1.02,0));
  box([.08,.11,.063], brass, connector);
  const outlet = part("Water outlet", V(0,.73,0));
  tube(V(-.07,0,0),V(-.37,-.06,0),.04,steel,outlet);
  tube(V(-.37,-.06,0),V(-.49,-.105,0),.033,paint,outlet);
  const pipe = part("Rising main", V(0,-1.17,0), true);
  const cylinder = part("Cylinder and liner", V(0,-2.39,0), true);
  const casing = part("Borehole casing", V(0,-1.39,0), true);
  function shellVariants(group, radius, length, source) {
    const opaque = source.clone();
    opaque.side = THREE.DoubleSide;
    const clear = opaque.clone();
    clear.transparent = true;
    clear.opacity = .23;
    clear.depthWrite = false;
    const a = V(0,-length/2,0), b = V(0,length/2,0);
    return {
      full:tube(a,b,radius,opaque,group,"open"),
      half:tube(a,b,radius,opaque,group,"half"),
      clear:tube(a,b,radius,clear,group,"open")
    };
  }
  const shells = [shellVariants(pipe,.049,1.99,pvc), shellVariants(cylinder,.076,.65,brass),
    shellVariants(casing,.129,2.68,mat(0x98a5aa))];
  const rod = part("Reciprocating rod", V(0,-.68,0));
  tube(V(0,-1.66,0),V(0,1.7,0),.013,steel,rod);
  const piston = part("Plunger and seals", V(0,-2.34,0));
  tube(V(0,-.04,0),V(0,.035,0),.065,brass,piston);
  [-.028,.023].forEach(y => tube(V(0,y,0),V(0,y+.014,0),.07,rubber,piston));
  const check = part("Plunger non-return valve", V(0,-2.27,0));
  tube(V(0,-.012,0),V(0,.012,0),.046,steel,check);
  const foot = part("Foot valve", V(0,-2.68,0));
  tube(V(0,-.025,0),V(0,.02,0),.07,brass,foot);
  const footDisk = tube(V(0,.025,0),V(0,.047,0),.045,steel,foot);
  const reservoir = part("Groundwater zone", V(0,-2.6,0));
  box([1.3,.08,.86], water, reservoir);
  const surface = new THREE.Group();
  const geology = new THREE.Group();
  environment.add(surface, geology);
  box([13,.17,7],earth,surface,V(0,-.175,-4.35));
  const exteriorGround = box([13,.15,6],earth,surface,V(0,-.19,2.1));
  const strata = [[1.05,[173,124,75]],[.95,[139,99,80]],[1.0,[102,84,72]]];
  let depth = -.17;
  for (const [height,color] of strata) {
    const material = new THREE.MeshStandardMaterial({map:texture(color, 49, 4), roughness:.98});
    const y = depth-height/2;
    box([4.7,height,.95],material,geology,V(0,y,-.9));
    for (const side of [-1,1]) box([.83,height,1.1],material,geology,V(side*1.94,y,.12));
    depth -= height;
  }
  for (let i=0; i<28; i++) {
    const x = (random()-.5)*11;
    const z = -1.15-random()*5.7;
    const height = .22+random()*.85;
    const trunk = V(x,height,z);
    tube(V(x,-.08,z),trunk,.025+height*.025,stems,surface);
    for (let n=0; n<3; n++) {
      const crown = mesh(new THREE.IcosahedronGeometry(.11+height*.27,1),leaf,surface,
        V(x+(n-1)*height*.24,height+.03,z+(n%2)*.08));
      crown.scale.set(1.45,.68,1);
    }
  }
  const pails = new THREE.Group();
  surface.add(pails);
  tube(V(-.54,.012,0),V(-.54,.22,0),.096,mat(0xd2a63b),pails,"open");
  const stream = new THREE.InstancedMesh(new THREE.SphereGeometry(.014,8,6),water,36);
  stream.frustumCulled = false;
  scene.add(stream);
  const particle = new THREE.Object3D();
  const defaults = {head:15, stroke:180, speed:30, seal:100, valve:100, friction:35, rate:1};
  const scenario = {
    normal:{}, seal:{seal:.55}, valve:{valve:.7}, friction:{friction:100},
    groundwater:{head:10}, efficiency:{efficiency:.5}, restriction:{diameter:.026, minor:12},
    rod:{stroke:.83,friction:30}, force:{lever:2,friction:60}
  };
  function parameters() {
    const s = scenario[id("fault").value];
    const head = +id("head").value + (s.head || 0);
    const stroke = +id("stroke").value / 1000 * (s.stroke || 1);
    const speed = +id("speed").value;
    const friction = +id("friction").value + (s.friction || 0);
    const diameter = s.diameter || .052;
    const area = Math.PI * .05**2 / 4;
    const flow = area * stroke * speed / 60 * (s.efficiency || .8) *
      +id("seal").value / 100 * (s.seal || 1) * +id("valve").value / 100 * (s.valve || 1);
    const velocity = 2 * flow / (Math.PI * diameter**2 / 4);
    const re = velocity * diameter / 1e-6;
    const blend = Math.max(0,Math.min(1,(re-2300)/1700));
    const frictionFactor = re ? (1-blend)*64/re + blend*.25/
      Math.log10(.0000015/(3.7*diameter)+5.74/re**.9)**2 : 0;
    const loss = (frictionFactor*(head+2)/diameter+(s.minor || 4))*velocity**2/(2*9.81);
    const pressure = 1000 * 9.81 * (head+loss);
    return {head,stroke,speed,friction,flow,pressure,force:(pressure*area+friction)/(s.lever||3)};
  }
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let running = !reduceMotion.matches, phase = 0, last = 0, queued = false, inView = true;
  let angle = .57, elevation = .14, distance = 8.2;
  let target = V(0,-.86,0);
  let drag = null;
  const setPlay = next => {running=next; last=0; id("play").textContent=running?"Pause":"Play"; request();};
  function preset(value) {
    const choices = {
      orbit:[.57,.14,8.2,V(0,-.86,0)], front:[0,.02,7.8,V(0,-.88,0)],
      below:[.4,.07,4.4,V(0,-1.83,0)], head:[.55,.27,4.2,V(0,.44,0)]
    };
    [angle,elevation,distance,target] = choices[value];
    if (id("view").value === "external" && value === "orbit") {
      target = V(0,.43,0); distance = 4.5;
    }
  }
  function configureView() {
    const view = id("view").value;
    const inspection = view === "inspect";
    id("component").hidden = id("component-label").hidden = !inspection;
    if (inspection) {
      target = components.get(id("component").value).origin.clone();
      distance = /main|rod|casing|apron/i.test(id("component").value) ? 5.3 : 2.25;
    } else preset(id("camera").value);
    request();
  }
  function render(now) {
    queued = false;
    const dt = last ? Math.min(.05,(now-last)/1000) : 0;
    last = now;
    const p = parameters();
    if (running) phase = (phase + dt * p.speed / 60 * +id("rate").value) % 1;
    const view = id("view").value;
    const external = view === "external";
    const inspect = view === "inspect";
    const explode = view === "exploded";
    const maintenance = view === "maintenance";
    surface.visible = !inspect && !explode;
    geology.visible = !external && !inspect && !explode;
    exteriorGround.visible = external;
    pails.visible = external;
    let i = 0;
    for (const [name, entry] of components) {
      entry.group.position.copy(entry.origin);
      if (explode) entry.group.position.x += ((i++ % 5)-2)*.55;
      entry.group.visible = !inspect || name === id("component").value;
    }
    if (external) [pipe,cylinder,casing,rod,piston,check,foot,reservoir].forEach(group => group.visible=false);
    const transparent = view === "transparent";
    housing.children.forEach(object => {
      object.material.transparent = transparent;
      object.material.opacity = transparent ? .3 : 1;
    });
    for (const shell of shells) {
      shell.full.visible = external || inspect || explode;
      shell.half.visible = !shell.full.visible && !transparent;
      shell.clear.visible = transparent;
    }
    const motion = -.5*p.stroke*Math.cos(2*Math.PI*phase);
    const rising = phase < .5;
    handle.rotation.z = -Math.asin(motion/.18);
    connector.position.y += motion;
    piston.position.y += motion;
    rod.position.y += motion;
    check.position.y += motion + (rising ? 0 : .025);
    footDisk.position.y = rising ? .053 : .037;
    reservoir.position.y = -.4-2.2*Math.min(1,p.head/45);
    if (maintenance && id("fault").value !== "normal") {
      piston.position.x += .18;
      foot.position.x -= .18;
    }
    stream.visible = !inspect && !explode && p.flow > 0;
    if (stream.visible) {
      const gain = Math.min(1,p.flow/.00017);
      for (let n=0; n<36; n++) {
        const t = (n/18 + phase*3) % 1;
        if (n < 18) particle.position.set(-.49-t*.23,.625-t*t*.58,Math.sin(n*4)*.025*t);
        else particle.position.set(.026,-2.62+t*3.24,0);
        particle.scale.setScalar(rising && (n < 18 || !external) ? .65 + gain*.55 : 0);
        particle.updateMatrix();
        stream.setMatrixAt(n,particle.matrix);
      }
      stream.instanceMatrix.needsUpdate = true;
    }
    const night = id("lighting").value === "night";
    scene.background = new THREE.Color(night ? 0x273e55 : 0xc7e2ed);
    scene.fog = new THREE.Fog(night ? 0x273e55 : 0xc7e2ed,8,21);
    sunlight.intensity = night ? .8 : 2.5;
    ambient.intensity = night ? 1.2 : 2.1;
    const dimensions = viewport.getBoundingClientRect();
    if (!dimensions.width || !dimensions.height) return;
    camera.aspect = dimensions.width/dimensions.height;
    camera.updateProjectionMatrix();
    const fit = distance * Math.max(1, .92/camera.aspect);
    camera.position.copy(target).add(V(Math.sin(angle)*Math.cos(elevation)*fit,
      Math.sin(elevation)*fit,Math.cos(angle)*Math.cos(elevation)*fit));
    camera.lookAt(target);
    const ratio = renderer.getPixelRatio();
    if (canvas.width !== Math.floor(dimensions.width * ratio) ||
        canvas.height !== Math.floor(dimensions.height * ratio)) {
      renderer.setSize(dimensions.width,dimensions.height,false);
    }
    renderer.render(scene,camera);
    id("phase").textContent = rising ? "Delivery · foot valve open" : "Return · plunger valve open";
    id("scrub").value = Math.round(phase*1000);
    const labels = {head:p.head+" m",stroke:(p.stroke*1000).toFixed(0)+" mm",speed:p.speed+" cycles/min",
      seal:id("seal").value+"%",valve:id("valve").value+"%",friction:p.friction+" N",rate:id("rate").value+"×"};
    for (const [name, value] of Object.entries(labels)) id(name+"V").value = value;
    id("flow").textContent = (p.flow*60000).toFixed(2);
    id("pressure").textContent = (p.pressure/1000).toFixed(1);
    id("force").textContent = p.force.toFixed(1);
    id("power").textContent = (1000*9.81*p.head*p.flow).toFixed(1);
    if (running && inView && !document.hidden) request();
  }
  function request() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(render);
  }
  function zoom(factor) {distance=Math.max(1,Math.min(14,distance*factor)); request();}
  canvas.addEventListener("pointerdown", event => {
    drag = [event.clientX,event.clientY];
    canvas.setPointerCapture(event.pointerId);
    canvas.dataset.dragging = "";
  });
  canvas.addEventListener("pointermove", event => {
    if (!drag) return;
    angle -= (event.clientX-drag[0])*.008;
    elevation = Math.max(-1.35,Math.min(1.35,elevation+(event.clientY-drag[1])*.008));
    drag = [event.clientX,event.clientY];
    request();
  });
  for (const name of ["pointerup","pointercancel","lostpointercapture"]) {
    canvas.addEventListener(name,()=>{drag=null; delete canvas.dataset.dragging;});
  }
  canvas.addEventListener("keydown", event => {
    if (!["ArrowLeft","ArrowRight","ArrowUp","ArrowDown","+","=","-"].includes(event.key)) return;
    event.preventDefault();
    if (event.key === "ArrowLeft") angle-=.14;
    if (event.key === "ArrowRight") angle+=.14;
    if (event.key === "ArrowUp") elevation=Math.min(1.35,elevation+.14);
    if (event.key === "ArrowDown") elevation=Math.max(-1.35,elevation-.14);
    if (event.key === "+" || event.key === "=") zoom(.85);
    if (event.key === "-") zoom(1.18);
    request();
  });
  id("play").onclick = () => setPlay(!running);
  id("zoomIn").onclick = () => zoom(.85);
  id("zoomOut").onclick = () => zoom(1.18);
  id("fullscreen").onclick = async () => {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else await viewport.requestFullscreen();
    } catch {
      id("scene-note").textContent = "Fullscreen is unavailable in this embed. Open the standalone edition.";
    }
  };
  id("reset").onclick = () => {
    for (const [name,value] of Object.entries(defaults)) id(name).value=value;
    id("view").value="cutaway"; id("camera").value="orbit";
    id("lighting").value="day"; id("fault").value="normal";
    phase=0; configureView(); setPlay(!reduceMotion.matches);
  };
  id("scrub").oninput = () => {phase=+id("scrub").value/1000; setPlay(false);};
  for (const name of ["view","camera","component"]) id(name).onchange=configureView;
  for (const name of [...Object.keys(defaults),"fault","lighting"]) id(name).oninput=request;
  new ResizeObserver(request).observe(viewport);
  new IntersectionObserver(entries => {inView=entries[0].isIntersecting; if (inView) request();}).observe(viewport);
  document.addEventListener("visibilitychange",()=>{last=0; if (!document.hidden) request();});
  setPlay(running);
})();
