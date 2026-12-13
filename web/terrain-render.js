/* global THREE */
"use strict";
(function terrainRender() {
  const {Vector3, Color, Group, Mesh, MeshStandardMaterial} = THREE;
  const relief = globalThis.KwaleRelief;
  const textures = globalThis.KWALE_TEXTURES || {};

  function surfaceMaterial(name, repeat, redraw) {
    const material = new MeshStandardMaterial({color: name === "ground" ? 0x926945 : 0x9c9c92,
      roughness: .9, normalScale: new THREE.Vector2(.71, .71)});
    const loader = new THREE.TextureLoader();
    for (const [kind, property] of [["diff", "map"], ["nor_gl", "normalMap"]]) {
      if (!textures[`${name}_${kind}`]) continue;
      const map = loader.load(textures[`${name}_${kind}`], redraw);
      map.wrapS = map.wrapT = THREE.RepeatWrapping;
      map.repeat.setScalar(repeat);
      map.anisotropy = 4;
      if (kind === "diff") map.colorSpace = THREE.SRGBColorSpace;
      material[property] = map;
    }
    if (material.map) material.color.set(0xffffff);
    return material;
  }

  function outdoorLight(renderer) {
    const width = 128, height = 64;
    const sky = new Uint8Array(width*height*4);
    for (let row=0; row<height; row++) {
      for (let col=0; col<width; col++) {
        const i = (row*width+col)*4;
        const above = Math.max(0, 1-2*row/height);
        const horizonGlow = Math.exp(-((row-height/2)**2)/105);
        const sunlight = Math.exp(-((row-19)**2+(col-39)**2)/89);
        sky[i] = Math.min(255, 105+33*above+41*horizonGlow+120*sunlight);
        sky[i+1] = Math.min(255, 94+77*above+52*horizonGlow+138*sunlight);
        sky[i+2] = Math.min(255, 82+126*above+66*horizonGlow+151*sunlight);
        sky[i+3] = 255;
      }
    }
    const dome = new THREE.DataTexture(sky,width,height);
    dome.colorSpace = THREE.SRGBColorSpace;
    dome.mapping = THREE.EquirectangularReflectionMapping;
    dome.needsUpdate = true;
    const generator = new THREE.PMREMGenerator(renderer);
    const map = generator.fromEquirectangular(dome).texture;
    dome.dispose();
    generator.dispose();
    return map;
  }

  function rangeMesh(site) {
    const {size, step, half} = relief;
    const span = 2*half*step;
    const geometry = new THREE.PlaneGeometry(span, span, size-1, size-1);
    geometry.rotateX(-Math.PI/2);
    const points = geometry.attributes.position;
    const colors = [];
    const base = new Color(0x6e8a60), upper = new Color(0xb1a175), shore = new Color(0x9eb8a6);
    for (let i=0; i<points.count; i++) {
      const height = site.height[i]/10;
      points.setY(i,height-site.center/10);
      const rise = (height-site.min/10)/Math.max(1,(site.max-site.min)/10);
      const shade = base.clone().lerp(upper,Math.max(0,rise-.05));
      if (height < 1) shade.lerp(shore,.48);
      colors.push(shade.r,shade.g,shade.b);
    }
    geometry.setAttribute("color",new THREE.Float32BufferAttribute(colors,3));
    geometry.computeVertexNormals();
    const map = new Group();
    map.add(new Mesh(geometry,new MeshStandardMaterial({vertexColors:true,roughness:.93,side:THREE.DoubleSide})));
    const levels = (site.max-site.min) > 600 ? 20 : 5;
    const segments = [], skirts = [];
    const offset = site.center/10;
    const lower = site.min/10-offset-42;
    const vertex = index => new Vector3().fromBufferAttribute(points,index);
    for (let i=0; i<geometry.index.count; i+=3) {
      const corners=[vertex(geometry.index.getX(i)),vertex(geometry.index.getX(i+1)),vertex(geometry.index.getX(i+2))];
      const min = Math.min(...corners.map(v=>v.y+offset));
      const max = Math.max(...corners.map(v=>v.y+offset));
      for (let height=Math.ceil(min/levels)*levels; height<max; height+=levels) {
        const cut=[];
        for (let edge=0; edge<3; edge++) {
          const a=corners[edge], b=corners[(edge+1)%3];
          const start=a.y+offset, end=b.y+offset;
          if ((start<height) !== (end<height)) cut.push(a.clone().lerp(b,(height-start)/(end-start)));
        }
        if (cut.length===2) for (const p of cut) segments.push(p.x,p.y+.6,p.z);
      }
    }
    for (let i=0; i<size-1; i++) {
      for (const [start,end] of [[i,i+1],[size*(size-1)+i,size*(size-1)+i+1],
        [i*size,(i+1)*size],[i*size+size-1,(i+1)*size+size-1]]) {
        const a=vertex(start), b=vertex(end);
        skirts.push(a.x,a.y,a.z,b.x,b.y,b.z,b.x,lower,b.z,
          a.x,a.y,a.z,b.x,lower,b.z,a.x,lower,a.z);
      }
    }
    const contourGeometry = new THREE.BufferGeometry();
    contourGeometry.setAttribute("position",new THREE.Float32BufferAttribute(segments,3));
    map.add(new THREE.LineSegments(contourGeometry,new THREE.LineBasicMaterial({color:0x556744,
      transparent:true,opacity:.59})));
    const borderGeometry = new THREE.BufferGeometry();
    borderGeometry.setAttribute("position",new THREE.Float32BufferAttribute(skirts,3));
    borderGeometry.computeVertexNormals();
    map.add(new Mesh(borderGeometry,new MeshStandardMaterial({color:0x877963,roughness:1,side:THREE.DoubleSide})));
    return map;
  }

  function closeGround(sample, material, cutaway) {
    const geometry = new THREE.PlaneGeometry(66,66,44,44);
    geometry.rotateX(-Math.PI/2);
    const position = geometry.attributes.position, uv = geometry.attributes.uv;
    for (let i=0; i<position.count; i++) {
      const x = position.getX(i), z = position.getZ(i);
      position.setY(i,sample(x,z));
      uv.setXY(i,x/2,z/2);
    }
    if (cutaway) {
      const indices = [];
      for (let i=0; i<geometry.index.count; i+=3) {
        const a=geometry.index.getX(i), b=geometry.index.getX(i+1), c=geometry.index.getX(i+2);
        const z=(position.getZ(a)+position.getZ(b)+position.getZ(c))/3;
        if (z < -1.08) indices.push(a,b,c);
      }
      geometry.setIndex(indices);
    }
    geometry.computeVertexNormals();
    const ground = new Mesh(geometry,material);
    ground.receiveShadow = true;
    return ground;
  }

  function soilSection(sample, surface) {
    const group = new Group();
    const stops = [0, .42, 1.16, 2.06, 3.31];
    const tones = [0xe2c1a0, 0xba9473, 0x9f8677, 0x776e66];
    const fill = [0x78533d, 0x654736, 0x52463c, 0x404441];
    const wave = (x, z, band) => .09 * Math.sin(x*3.4+z*.7+band) +
      .04 * Math.sin(x*9.2-z*2.6+band*.7);
    // Front and side faces follow the same undulating horizons. The open centre exposes the casing.
    const outline = [[-2.8,.30],[-1.32,.13],[-.94,-.24],[-.71,-1.08],
      [.67,-1.08],[.97,-.33],[1.42,.17],[2.8,.29],[2.8,-1.5]];
    const cap = [], capUV = [];
    for (let segment=1; segment<outline.length-1; segment++) {
      const [x0,z0]=outline[segment-1], [x1,z1]=outline[segment];
      const steps=Math.ceil(Math.abs(x1-x0)*16);
      for (let col=0; col<steps; col++) {
        const u=col/steps, v=(col+1)/steps;
        const a=[x0+(x1-x0)*u,z0+(z1-z0)*u], b=[x0+(x1-x0)*v,z0+(z1-z0)*v];
        for (const [x,z] of [a,[a[0],-1.5],[b[0],-1.5],a,[b[0],-1.5],b]) {
          cap.push(x,sample(x,z),z);
          capUV.push(x/2,z/2);
        }
      }
    }
    const capGeometry=new THREE.BufferGeometry();
    capGeometry.setAttribute("position",new THREE.Float32BufferAttribute(cap,3));
    capGeometry.setAttribute("uv",new THREE.Float32BufferAttribute(capUV,2));
    capGeometry.computeVertexNormals();
    const topMaterial=surface.clone();
    topMaterial.side=THREE.DoubleSide;
    const topFace=new Mesh(capGeometry,topMaterial);
    topFace.receiveShadow=true;
    group.add(topFace);
    for (let band=0; band<tones.length; band++) {
      const points=[], uvs=[], colors=[], triangles=[];
      for (let segment=1; segment<outline.length; segment++) {
        const [x0,z0]=outline[segment-1], [x1,z1]=outline[segment];
        const columns=Math.max(5,Math.ceil(14*Math.hypot(x1-x0,z1-z0)));
        const rows=Math.ceil((stops[band+1]-stops[band])*14);
        const start=points.length/3;
        for (let r=0; r<=rows; r++) for (let c=0; c<=columns; c++) {
          const u=c/columns, v=r/rows;
          const x=x0+(x1-x0)*u, z=z0+(z1-z0)*u;
          const top=sample(x,z);
          const upper=top-stops[band]+(band ? wave(x,z,band) : 0);
          const lower=top-stops[band+1]+wave(x,z,band+1);
          const y=upper+(lower-upper)*v;
          const grain=.037*Math.sin(x*27+y*14+z*9)+.025*Math.sin(x*47-y*20-z*15);
          const tint=.83+.15*Math.sin(x*3.9+y*7+z*6)*Math.cos(x*5.4-y*8.1);
          points.push(x,y,z+grain);
          uvs.push((x+z*.43)*1.05,y*1.22);
          colors.push(tint+.07,tint+.03,tint);
          if (c<columns && r<rows) {
            const a=start+r*(columns+1)+c, b=a+1, d=a+columns+1;
            triangles.push(a,d,b,b,d,d+1);
          }
        }
      }
      const geometry=new THREE.BufferGeometry();
      geometry.setAttribute("position",new THREE.Float32BufferAttribute(points,3));
      geometry.setAttribute("uv",new THREE.Float32BufferAttribute(uvs,2));
      geometry.setAttribute("color",new THREE.Float32BufferAttribute(colors,3));
      geometry.setIndex(triangles);
      geometry.computeVertexNormals();
      const material=surface.clone();
      material.color.set(tones[band]);
      material.emissive.set(fill[band]);
      material.emissiveIntensity=.38;
      material.side=THREE.DoubleSide;
      material.vertexColors=true;
      material.normalScale.set(.92,.92);
      const face=new Mesh(geometry,material);
      face.receiveShadow=true;
      group.add(face);
    }
    return group;
  }

  function vegetation(sample, random) {
    const landscape = new Group();
    const bark = new MeshStandardMaterial({color:0x5d4b36,roughness:.98});
    const branchGeometry = new THREE.CylinderGeometry(.4,1,1,6);
    const leafGeometry = new THREE.BufferGeometry();
    leafGeometry.setAttribute("position",new THREE.Float32BufferAttribute([
      0,0,0, .10,.045,0, .22,0,.025, 0,0,0, .22,0,.025, .10,-.045,0
    ],3));
    leafGeometry.computeVertexNormals();
    const leaves = new THREE.InstancedMesh(leafGeometry,new MeshStandardMaterial({roughness:.82,
      side:THREE.DoubleSide}),6600);
    const stem = new Vector3(0,1,0);
    const pose = new THREE.Object3D();
    const leafTones = [0x34451e,0x4d5825,0x66713c,0x465d31,0x758048].map(hex=>new Color(hex));
    let index = 0;
    function branch(start,end,radius) {
      const tree = new Mesh(branchGeometry,bark);
      tree.position.copy(start).add(end).multiplyScalar(.5);
      tree.scale.set(radius,start.distanceTo(end),radius);
      tree.quaternion.setFromUnitVectors(stem,end.clone().sub(start).normalize());
      tree.castShadow = true;
      landscape.add(tree);
    }
    for (let i=0; i<13; i++) {
      const x=(random()-.5)*26, z=-3-random()*23;
      if (Math.abs(x)<2.4 && z>-6) continue;
      const base=new Vector3(x,sample(x,z)-.05,z);
      const height=1.8+random()*2.5;
      const fork=base.clone().add(new Vector3((random()-.5)*.55,height*.63,(random()-.5)*.5));
      branch(base,fork,.04+height*.027);
      for (let j=0; j<6; j++) {
        const angle=j*Math.PI/3+random()*.8, spread=height*(.16+random()*.20);
        const top=fork.clone().add(new Vector3(Math.cos(angle)*spread,height*(.18+random()*.30),Math.sin(angle)*spread));
        branch(fork,top,.025+height*.012);
        for (let n=0; n<82; n++) {
          const radius=Math.sqrt(random())*(.29+spread*.47), direction=2*Math.PI*random();
          pose.position.set(top.x+radius*Math.cos(direction),top.y+(random()-.48)*(.38+spread*.24),
            top.z+radius*Math.sin(direction));
          pose.rotation.set(random()*2,random()*6.28,random()*4.2);
          pose.scale.setScalar(.75+random()*1.36);
          pose.updateMatrix();
          leaves.setMatrixAt(index,pose.matrix);
          leaves.setColorAt(index++,leafTones[Math.floor(random()*leafTones.length)]);
        }
      }
    }
    leaves.count=index;
    leaves.castShadow=true;
    leaves.receiveShadow=true;
    landscape.add(leaves);

    const blade = new THREE.BufferGeometry();
    blade.setAttribute("position", new THREE.Float32BufferAttribute([
      -.014,0,0, .014,0,0, .015,.17,.028, -.014,0,0, .015,.17,.028, -.012,.16,.028,
      -.012,.16,.028, .015,.17,.028, .045,.31,.055
    ],3));
    blade.computeVertexNormals();
    const grass = new THREE.InstancedMesh(blade,new MeshStandardMaterial({side:THREE.DoubleSide,roughness:1}),3200);
    const grasses = [0x5f622f,0x7b733c,0x817b43,0x738951,0x474f26].map(hex=>new Color(hex));
    index=0;
    for (let i=0; i<440; i++) {
      const x=(random()-.5)*30, z=(random()-.7)*24;
      if (z>-.9 || (Math.abs(x)<1.5 && z>-4)) continue;
      for (let j=0; j<7; j++) {
        const east=x+(random()-.5)*.15, south=z+(random()-.5)*.15;
        pose.position.set(east,sample(east,south),south);
        pose.rotation.set(0,random()*6.28,0);
        pose.scale.setScalar(.38+random()*.88);
        pose.updateMatrix();
        grass.setMatrixAt(index,pose.matrix);
        grass.setColorAt(index++,grasses[Math.floor(random()*grasses.length)]);
      }
    }
    grass.count=index;
    grass.receiveShadow=true;
    landscape.add(grass);
    return landscape;
  }

  globalThis.KwaleTerrainRender = {surfaceMaterial,outdoorLight,rangeMesh,closeGround,soilSection,vegetation};
})();
