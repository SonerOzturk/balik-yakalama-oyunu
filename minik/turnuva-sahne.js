function buildTournamentWater(T, scene) {
  const geometry = new T.PlaneGeometry(220, 220, 72, 72);
  geometry.rotateX(-Math.PI / 2);
  const material = new T.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { time: { value: 0 } },
    vertexShader: `
      varying vec3 waterPosition;
      void main() {
        vec4 world = modelMatrix * vec4(position, 1.0);
        waterPosition = world.xyz;
        gl_Position = projectionMatrix * viewMatrix * world;
      }
    `,
    fragmentShader: `
      uniform float time;
      varying vec3 waterPosition;

      vec2 wave(vec2 p, vec2 direction, float frequency, float speed, float strength) {
        return direction * cos(dot(p,direction) * frequency + time * speed) * strength;
      }

      float noise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        vec4 dots = vec4(dot(i, vec2(127.1,311.7)), dot(i+vec2(1.0,0.0),vec2(127.1,311.7)),
                        dot(i+vec2(0.0,1.0),vec2(127.1,311.7)), dot(i+1.0,vec2(127.1,311.7)));
        vec4 n = fract(sin(dots) * 43758.5453);
        return mix(mix(n.x,n.y,f.x), mix(n.z,n.w,f.x), f.y);
      }

      void main() {
        vec2 p = waterPosition.xz;
        vec3 look = normalize(cameraPosition - waterPosition);
        float dist = distance(cameraPosition, waterPosition);
        float rough = noise(p * .32 + vec2(time*.08,-time*.12));
        vec2 waves = wave(p,vec2(.92,.39),1.25,.9,.072)
                   + wave(p,vec2(-.31,.95),2.8,-1.45,.067)
                   + wave(p,vec2(.65,-.76),5.9,1.8,.046)
                   + wave(p,vec2(.16,.99),12.1,2.0,.028);
        vec3 normal = normalize(vec3(waves.x, 1.0, waves.y));
        float lightAngle = clamp(dot(normal,look),0.0,1.0);
        float fresnel = pow(1.0-lightAngle,2.6);
        vec3 reflectRay = reflect(-look,normal);
        vec3 light = normalize(vec3(-.43,.29,-.86));
        float shine = pow(max(dot(reflectRay,light),0.0),96.0);
        float streaks = sin((p.y + rough*.23)*9.0 + p.x * .48 + time*1.68)*.5+.5;
        vec3 deep = vec3(.064,.235,.243);
        vec3 bright = vec3(.34,.50,.53);
        vec3 reflected = mix(deep,bright,.12 + fresnel*.73);
        reflected += vec3(.23,.30,.28) * (rough*.14 + streaks*.075*rough);
        reflected += vec3(1.0,.86,.58) * shine*.42;
        float opacity = mix(.91,.98,fresnel) * (1.0 - smoothstep(26.0,67.0,dist));
        gl_FragColor = vec4(reflected,opacity);
      }
    `
  });
  const water = new T.Mesh(geometry, material);
  water.name = 'LakeSurface';
  scene.add(water);
  return { geometry, update(time) { material.uniforms.time.value = time; } };
}

function buildTournamentBoat(T, boat) {
  boat.name = 'FishingBoat';
  const stations = [
    [4.0,.04,1.05], [4.35,.49,.98], [4.9,1.04,.86], [5.65,1.42,.79],
    [6.65,1.59,.74], [7.8,1.61,.72], [9.0,1.54,.74], [10.0,1.39,.77], [10.19,1.34,.79]
  ];
  const blue = new T.MeshStandardMaterial({ color: 0x284f54, roughness: .35, metalness: .24, side: T.DoubleSide });
  const cream = new T.MeshStandardMaterial({ color: 0xd6d1b8, roughness: .62, side: T.DoubleSide });
  const rail = new T.MeshStandardMaterial({ color: 0xe7dfca, roughness: .44, metalness: .12 });
  const iron = new T.MeshStandardMaterial({ color: 0x3e4645, roughness: .35, metalness: .6 });
  const cushion = new T.MeshStandardMaterial({ color: 0x494b3d, roughness: .9 });
  const leather = new T.MeshStandardMaterial({ color: 0x907252, roughness: .77 });
  const add = (geo, mat, x=0, y=0, z=0) => {
    const mesh = new T.Mesh(geo, mat);
    mesh.position.set(x,y,z);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    boat.add(mesh);
    return mesh;
  };

  function hull(profile, width, material) {
    const coords = [];
    const triangles = [];
    for (let i = 0; i < stations.length; i++) {
      const [z, half, gunwale] = stations[i];
      for (const [x, level] of profile) coords.push(x*half*width, T.MathUtils.lerp(-.54,gunwale,level), z);
      if (!i) continue;
      for (let j = 0; j < profile.length-1; j++) {
        const a = (i-1)*profile.length+j;
        const b = i*profile.length+j;
        triangles.push(a,b,a+1,b,b+1,a+1);
      }
    }
    const geo = new T.BufferGeometry();
    geo.setAttribute('position',new T.Float32BufferAttribute(coords,3));
    geo.setIndex(triangles);
    geo.computeVertexNormals();
    return add(geo,material);
  }
  hull([[-1,1],[-.91,.77],[-.74,.34],[-.52,0],[.52,0],[.74,.34],[.91,.77],[1,1]],1,blue);
  hull([[-1,1],[-.92,.57],[.92,.57],[1,1]],.96,cream);
  add(new T.BoxGeometry(2.63,.96,.09),blue,0,.25,10.16);

  for (const side of [-1,1]) {
    const upper = stations.map(([z,w,y]) => new T.Vector3(side*w,y,z));
    const stripe = stations.map(([z,w,y]) => new T.Vector3(side*w*.988,y-.09,z));
    add(new T.TubeGeometry(new T.CatmullRomCurve3(upper),42,.069,7,false),rail);
    add(new T.TubeGeometry(new T.CatmullRomCurve3(stripe),42,.018,5,false),rail);
  }
  add(new T.BoxGeometry(2.78,.10,.16),rail,0,.78,10.16);

  const grain = document.createElement('canvas');
  grain.width = 256;
  grain.height = 256;
  const ctx = grain.getContext('2d');
  ctx.fillStyle = '#8c7152';
  ctx.fillRect(0,0,256,256);
  for (let i=0; i<690; i++) {
    const x = Math.random()*256;
    ctx.strokeStyle = i % 3 ? 'rgba(48,30,18,.06)' : 'rgba(223,194,144,.15)';
    ctx.beginPath();
    ctx.moveTo(x,0);
    ctx.bezierCurveTo(x+Math.random()*4,80,x-Math.random()*4,172,x,256);
    ctx.stroke();
  }
  const grainMap = new T.CanvasTexture(grain);
  grainMap.encoding = T.sRGBEncoding;
  const boards = new T.MeshStandardMaterial({ map:grainMap, roughness:.82 });
  for (let i=0; i<9; i++) {
    const x = (i-4)*.245;
    const front = 4.77+Math.abs(x)*.56;
    add(new T.BoxGeometry(.234,.095,10.07-front),boards,x,.38,(10.07+front)/2);
  }
  for (const z of [5.75,9.35]) {
    add(new T.BoxGeometry(2.3,.10,.53),boards,0,.65,z);
    add(new T.BoxGeometry(1.12,.115,.40),cushion,0,.75,z);
  }
  const cleats = [[1.37,6.61],[-1.35,6.61],[1.16,9.87],[-1.16,9.87]];
  for (const [x,z] of cleats) {
    add(new T.BoxGeometry(.11,.05,.24),iron,x,.77,z);
    add(new T.BoxGeometry(.11,.065,.33),iron,x,.827,z);
  }
  add(new T.CylinderGeometry(.13,.085,.83,12),iron,0,.40,10.35);
  const motorPaint = new T.MeshStandardMaterial({ color: 0x303b3c, roughness: .55, metalness: .25 });
  const motorHood = add(new T.SphereGeometry(1,24,14),motorPaint,0,.91,10.30);
  motorHood.scale.set(.31,.24,.29);
  add(new T.BoxGeometry(.40,.28,.40),leather,-.92,.56,8.46);

  const shadowCanvas = document.createElement('canvas');
  shadowCanvas.width = shadowCanvas.height = 64;
  const shadowCtx = shadowCanvas.getContext('2d');
  const shadow = shadowCtx.createRadialGradient(32,32,3,32,32,32);
  shadow.addColorStop(0,'rgba(18,19,12,.57)');
  shadow.addColorStop(1,'rgba(18,19,12,0)');
  shadowCtx.fillStyle = shadow;
  shadowCtx.fillRect(0,0,64,64);
  const contact = add(new T.PlaneGeometry(1.48,1.25),new T.MeshBasicMaterial({
    map:new T.CanvasTexture(shadowCanvas), transparent:true, depthWrite:false
  }),.01,.432,8.12);
  contact.rotation.x = -Math.PI/2;
  contact.castShadow = false;

  const dog = buildBoatDog(T);
  dog.position.set(.07,.43,8.13);
  dog.rotation.y = -.46;
  boat.add(dog);
  return dog;
}

function buildBoatDog(T) {
  const root = new T.Group();
  root.name = 'GoldenRetriever';
  const coat = new T.MeshStandardMaterial({ vertexColors:true, roughness:.96 });
  coat.onBeforeCompile = shader => {
    shader.vertexShader = 'varying vec3 vCoatPoint;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\n vCoatPoint = position;'
    );
    shader.fragmentShader = 'varying vec3 vCoatPoint;\n' + shader.fragmentShader.replace(
      '#include <color_fragment>', `
      #include <color_fragment>
      float flow = vCoatPoint.y * 26.0 + sin(vCoatPoint.z * 19.0) * 3.1;
      float fine = sin(vCoatPoint.x * 190.0 + flow) * cos(vCoatPoint.z * 132.0 - flow * .6);
      float tufts = sin(vCoatPoint.x * 72.0 + vCoatPoint.z * 68.0 + flow * .73);
      diffuseColor.rgb *= .92 + fine * .053 + tufts * .048;
      `
    );
  };
  const dark = new T.MeshStandardMaterial({ color:0x251a14,roughness:.55 });
  const iris = new T.MeshStandardMaterial({ color:0x49280e,roughness:.29 });
  const collar = new T.MeshStandardMaterial({ color:0x245046,roughness:.81 });
  const geometry = new T.SphereGeometry(1,24,16);
  const colors = new T.Color();
  const fur = (tint, x,y,z, sx,sy,sz, parent=root, rx=0, rz=0) => {
    const shape = geometry.clone();
    const points = shape.attributes.position;
    const color = [];
    const base = new T.Color(tint).convertSRGBToLinear();
    for (let i=0; i<points.count; i++) {
      const wave = Math.sin(points.getX(i)*37 + points.getZ(i)*23);
      const grain = Math.cos(points.getY(i)*71 + points.getX(i)*19)*wave;
      colors.copy(base).multiplyScalar(.77 + points.getY(i)*.10 + grain*.10);
      color.push(colors.r,colors.g,colors.b);
    }
    shape.setAttribute('color',new T.Float32BufferAttribute(color,3));
    const mesh = new T.Mesh(shape,coat);
    mesh.position.set(x,y,z);
    mesh.scale.set(sx,sy,sz);
    mesh.rotation.set(rx,0,rz);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    parent.add(mesh);
    return mesh;
  };
  const feature = (material,x,y,z,sx,sy,sz,parent) => {
    const mesh = new T.Mesh(geometry,material);
    mesh.position.set(x,y,z);
    mesh.scale.set(sx,sy,sz);
    parent.add(mesh);
  };

  fur(0xcb874a,0,.57,.22,.35,.55,.43);
  fur(0xcf9558,0,.86,-.10,.34,.57,.40,root,-.18);
  fur(0xdfad70,0,1.13,-.28,.28,.39,.31,root,-.24);
  fur(0xebbb80,0,.86,-.34,.265,.43,.18,root,-.11);
  const neckBand = new T.Mesh(new T.TorusGeometry(.265,.026,8,28),collar);
  neckBand.rotation.x = Math.PI/2-.2;
  neckBand.scale.y = .92;
  neckBand.position.set(0,1.25,-.24);
  root.add(neckBand);
  for (const side of [-1,1]) {
    fur(0xc18448,side*.28,.32,.27,.20,.29,.34,root,.24);
    fur(0xd5a06b,side*.16,.39,-.36,.105,.39,.135,root,-.13);
    fur(0xe3b77e,side*.16,.105,-.43,.121,.097,.185);
    fur(0xd2a16a,side*.28,.092,.17,.145,.086,.22);
  }

  const tail = new T.Group();
  tail.name = 'DogTail';
  tail.position.set(-.17,.12,.46);
  fur(0xc28247,-.19,.03,.26,.15,.11,.34,tail,.06,-.18);
  fur(0xdeab69,-.35,.027,.51,.15,.09,.24,tail,.1,.34);
  root.add(tail);

  const head = new T.Group();
  head.name = 'DogHead';
  head.position.set(0,1.49,-.29);
  root.add(head);
  fur(0xd49b59,0,.11,-.07,.285,.255,.30,head);
  fur(0xc99054,0,-.065,-.10,.243,.197,.263,head);
  fur(0xe1af75,0,-.10,-.35,.169,.112,.265,head,-.12);
  fur(0xd7a068,0,-.19,-.34,.135,.063,.235,head);
  feature(dark,0,-.108,-.585,.104,.067,.063,head);
  for (const side of [-1,1]) {
    fur(0xb5793e,side*.257,-.046,-.04,.09,.224,.17,head,.31,side*.34);
    fur(0xbd8244,side*.229,-.183,-.03,.085,.12,.124,head,.4,side*.25);
    feature(dark,side*.176,.032,-.286,.053,.043,.049,head);
    feature(iris,side*.187,.032,-.321,.026,.030,.021,head);
    feature(dark,side*.190,.033,-.333,.016,.019,.011,head);
  }
  return root;
}

function applyTournamentFishFinish(T, fishBody) {
  const material = fishBody.material.clone();
  material.color.lerp(new T.Color(0x9aada1),.27);
  material.roughness = .34;
  material.metalness = .19;
  material.onBeforeCompile = shader => {
    shader.vertexShader = 'varying vec3 vFishSkin;\n' + shader.vertexShader.replace(
      '#include <begin_vertex>', '#include <begin_vertex>\n vFishSkin = position;'
    );
    shader.fragmentShader = 'varying vec3 vFishSkin;\n' + shader.fragmentShader.replace(
      '#include <color_fragment>', `
      #include <color_fragment>
      float belt = vFishSkin.y * 47.0;
      vec2 tile = vec2(vFishSkin.z * 36.0 + mod(floor(belt),2.0)*.5,belt);
      vec2 scalePos = fract(tile)-.5;
      float edge = 1.0-smoothstep(.055,.16,abs(length(scalePos*vec2(.84,1.2))-.37));
      float band = sin(vFishSkin.z * 8.2 + vFishSkin.y*5.1);
      diffuseColor.rgb *= .85 + edge*.11 + band*.045;
      `
    );
  };
  fishBody.material = material;
}
