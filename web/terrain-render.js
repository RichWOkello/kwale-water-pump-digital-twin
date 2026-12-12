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

  globalThis.KwaleTerrainRender = {surfaceMaterial,outdoorLight,rangeMesh,closeGround,vegetation};
})();
