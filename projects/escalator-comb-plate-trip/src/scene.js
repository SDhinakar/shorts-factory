// Three.js studio lighting (cool slate transit station backdrop)
import * as THREE from 'three';
import { makePost } from '/core/three/post.js';

export function createStudioScene(canvas, W, H) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
  renderer.setSize(W, H, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.18;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(256, 200, 20, 256, 256, 360);
  g.addColorStop(0, '#293342');
  g.addColorStop(0.55, '#151a24');
  g.addColorStop(1, '#0a0c12');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  scene.background = tex;

  const camera = new THREE.PerspectiveCamera(35, W / H, 0.05, 40);
  scene.add(new THREE.HemisphereLight(0xdde8ff, 0x222834, 1.35));

  const keyLight = new THREE.DirectionalLight(0xf6f8ff, 2.7);
  keyLight.position.set(2.4, 3.2, 3.4);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xaad0ff, 1.2);
  fillLight.position.set(-2.6, 0.9, 1.8);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0x98c2ff, 2.4);
  scene.add(rimLight);

  const tripGlow = new THREE.PointLight(0xff6b3d, 0.0, 2.8, 1.5);
  tripGlow.position.set(0.25, 0.05, 0.75);
  scene.add(tripGlow);

  const post = makePost(renderer, scene, camera, W, H, { ssaa: 1.25, ao: true, aoRadius: 0.20, aoAmt: 0.65 });
  post.bloom.strength = 0.28;
  post.bloom.threshold = 1.15;
  post.dof.aper = 1.8;
  post.dof.maxCoc = 6;

  return { renderer, scene, camera, rimLight, tripGlow, post };
}
