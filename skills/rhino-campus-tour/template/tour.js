import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const byId = id => document.getElementById(id);
const status = byId('status');
start().catch(error => {
  status.textContent = '三维模型无法打开。请使用支持 WebGL 2 的浏览器。';
  console.error(error);
});

async function start() {
  const compressed = Uint8Array.from(atob(byId('geometry').textContent), char => char.charCodeAt(0));
  const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
  const bytes = new Uint8Array(await new Response(stream).arrayBuffer());
  const view = new DataView(bytes.buffer);
  const metadataLength = view.getUint32(0, true);
  const data = JSON.parse(new TextDecoder().decode(bytes.subarray(4, 4 + metadataLength)));
  let offset = (metadataLength + 7) & ~3;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#dce7dd');
  const renderer = new THREE.WebGLRenderer({antialias:true});
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.65));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const canvas = renderer.domElement;
  byId('scene').append(canvas);
  const camera = new THREE.PerspectiveCamera(40, 1, 0.08, 1600);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true;
  controls.maxPolarAngle = Math.PI * 0.495;

  const model = new THREE.Group();
  const upper = [];
  const obstacles = [];
  const floors = [];
  for (const group of data.groups) {
    const geometry = new THREE.BufferGeometry();
    const position = new Float32Array(bytes.buffer, offset, group.vertices * 3);
    offset += position.byteLength;
    const indices = new Uint32Array(bytes.buffer, offset, group.indices);
    offset += indices.byteLength;
    geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
    geometry.setIndex(new THREE.BufferAttribute(indices, 1));
    geometry.computeVertexNormals();
    const material = new THREE.MeshStandardMaterial({color:group.color, side:THREE.DoubleSide, roughness:0.86});
    const mesh = new THREE.Mesh(geometry, material);
    mesh.castShadow = !group.flat && !group.terrain;
    mesh.receiveShadow = true;
    if (group.upper) upper.push(mesh);
    if (group.wall) obstacles.push(mesh);
    if (group.floor) floors.push(mesh);
    model.add(mesh);
  }
  scene.add(model);

  const bounds = new THREE.Box3().setFromPoints(data.bounds.map(point => new THREE.Vector3(...point)));
  const center = bounds.getCenter(new THREE.Vector3());
  const size = bounds.getSize(new THREE.Vector3());
  const span = Math.max(size.x,size.z);
  const base = new THREE.Mesh(new THREE.PlaneGeometry(span * 24, span * 24),
    new THREE.MeshStandardMaterial({color:'#c3d4c4', roughness:1}));
  base.rotation.x = -Math.PI/2;
  base.position.set(center.x, -6.15, center.z);
  base.receiveShadow = true;
  scene.add(base, new THREE.HemisphereLight('#fff6e3', '#9daea4', 2.15));
  const sun = new THREE.DirectionalLight('#fff2d7', 2.35);
  sun.position.copy(center).add(new THREE.Vector3(-span,.95*span,.6*span));
  sun.target.position.copy(center);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048,2048);
  Object.assign(sun.shadow.camera,{left:-span,right:span,top:span,bottom:-span,far:span*4});
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.bias = -.00017;
  sun.shadow.normalBias = .11;
  scene.add(sun,sun.target);

  const teaching = new THREE.Vector3(...data.teaching);
  const walkStart = new THREE.Vector3(...data.walk);
  const walkLook = new THREE.Vector3(...data.look);
  const orbitTarget = center.clone();
  orbitTarget.y = bounds.min.y + size.y*.29;
  const views = {
    campus: {target:orbitTarget, offset:new THREE.Vector3(.7,.68,.85), distance:span, hint:'拖动旋转 · 滚轮或双指缩放'},
    teaching: {target:teaching, offset:new THREE.Vector3(.7,.52,.62), distance:data.focusSpan, hint:'拖动查看教学楼与运动场'},
    section: {target:teaching, offset:new THREE.Vector3(.6,.91,.61), distance:data.focusSpan, hint:'已隐藏教学区上部楼层 · 可旋转查看内部'},
    walk: {target:walkLook, hint:'拖动转头 · WASD 或方向键移动 · Esc 返回总览'}
  };
  const pin = byId('pin');
  const keys = new Set();
  const arrows = {ArrowUp:'w', ArrowLeft:'a', ArrowDown:'s', ArrowRight:'d'};
  const angles = new THREE.Euler(0,0,0,'YXZ');
  const ray = new THREE.Raycaster();
  const down = new THREE.Vector3(0,-1,0);
  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let mode = 'campus';
  let transition;
  let pointer;
  let lastTime = performance.now();
  const orbitDistance = () => Math.min(2.65, Math.max(1, 1.25 / camera.aspect));
  function switchView(next, animate = true) {
    mode = next;
    document.body.dataset.mode = next;
    camera.near = next === 'walk' ? 0.08 : 1.0;
    camera.updateProjectionMatrix();
    renderer.shadowMap.needsUpdate = true;
    keys.clear();
    pointer = null;
    for (const mesh of upper) mesh.visible = next !== 'section';
    for (const button of document.querySelectorAll('[data-view]')) {
      button.setAttribute('aria-pressed',String(button.dataset.view === next));
    }
    byId('steps').hidden = next !== 'walk';
    const view = views[next];
    byId('hint').textContent = view.hint;
    const destination = next === 'walk' ? walkStart : view.target.clone().addScaledVector(view.offset,view.distance*orbitDistance());
    transition = {
      from:camera.position.clone(), fromTarget:controls.target.clone(),
      to:destination, toTarget:view.target, start:performance.now(),
      duration: animate && !reducedMotion ? 850 : 0
    };
    controls.enabled = false;
  }
  function resize() {
    camera.aspect = innerWidth / innerHeight;
    renderer.setSize(innerWidth,innerHeight);
    camera.updateProjectionMatrix();
  }
  addEventListener('resize',resize);
  resize();
  switchView('campus',false);
  document.querySelectorAll('[data-view]').forEach(button => {
    button.addEventListener('click', () => switchView(button.dataset.view));
  });
  pin.onclick = () => switchView('teaching');
  addEventListener('keydown', event => {
    if (event.key === 'Escape') switchView('campus');
    if (mode !== 'walk') return;
    const key = arrows[event.key] || event.key.toLowerCase();
    if ('wasd'.split('').includes(key)) {
      keys.add(key);
      event.preventDefault();
    }
  });
  addEventListener('keyup',event => keys.delete(arrows[event.key] || event.key.toLowerCase()));
  addEventListener('blur',() => keys.clear());
  document.querySelectorAll('[data-key]').forEach(button => {
    button.addEventListener('pointerdown',event => {
      keys.add(button.dataset.key);
      button.setPointerCapture(event.pointerId);
    });
    button.addEventListener('lostpointercapture',() => keys.delete(button.dataset.key));
  });
  canvas.addEventListener('pointerdown',event => {
    if (mode !== 'walk' || transition) return;
    pointer = {id:event.pointerId,x:event.clientX,y:event.clientY};
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('lostpointercapture',() => { pointer = null; });
  canvas.addEventListener('pointermove',event => {
    if (!pointer || pointer.id !== event.pointerId) return;
    angles.setFromQuaternion(camera.quaternion);
    angles.y -= (event.clientX - pointer.x)*.004;
    angles.x = THREE.MathUtils.clamp(angles.x - (event.clientY - pointer.y)*.004,-1.35,1.35);
    camera.quaternion.setFromEuler(angles);
    pointer.x = event.clientX;
    pointer.y = event.clientY;
  });

  function move(dt) {
    if (!keys.size) return;
    const forward = camera.getWorldDirection(new THREE.Vector3());
    forward.y = 0;
    forward.normalize();
    const right = new THREE.Vector3(-forward.z,0,forward.x);
    const step = forward.multiplyScalar(Number(keys.has('w'))-Number(keys.has('s')))
      .addScaledVector(right, Number(keys.has('d'))-Number(keys.has('a')));
    if (!step.lengthSq()) return;
    step.normalize();
    const distance = 3.1*dt;
    ray.set(camera.position,step);
    ray.far = distance + .3;
    if (ray.intersectObjects(obstacles,false).length) return;
    const next = camera.position.clone().addScaledVector(step,distance);
    ray.set(next.clone().add(new THREE.Vector3(0,.35,0)),down);
    ray.far = 2.6;
    const ground = ray.intersectObjects(floors,false)[0];
    if (ground && Math.abs(ground.point.y + 1.62 - next.y) < .45) {
      next.y = ground.point.y + 1.62;
      camera.position.copy(next);
    }
  }

  function frame(now) {
    const dt = Math.min((now-lastTime)/1000,.04);
    lastTime = now;
    if (transition) {
      const fraction = transition.duration ? Math.min((now-transition.start)/transition.duration,1) : 1;
      const easing = fraction*fraction*(3-2*fraction);
      camera.position.lerpVectors(transition.from,transition.to,easing);
      controls.target.lerpVectors(transition.fromTarget,transition.toTarget,easing);
      camera.lookAt(controls.target);
      if (fraction >= 1) {
        transition = null;
        controls.enabled = mode !== 'walk';
      }
    } else if (mode === 'walk') move(dt);
    else controls.update();
    renderer.render(scene,camera);
    const mark = new THREE.Vector3(...data.pin).project(camera);
    pin.hidden = mode !== 'campus' || mark.z > 1 || Math.abs(mark.x) > .92 || Math.abs(mark.y) > .9;
    if (!pin.hidden) {
      pin.style.left = ((mark.x+1)*50)+'%';
      pin.style.top = ((1-mark.y)*50)+'%';
    }
  }
  renderer.setAnimationLoop(frame);
  byId('views').hidden = false;
  status.hidden = true;
}
