// Three.js studio lighting (chilled kitchen slate + icy cyan fill + warm tungsten rim)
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
  g.addColorStop(0, '#2a3442');
  g.addColorStop(0.55, '#171d26');
  g.addColorStop(1, '#090b10');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  scene.background = tex;

  const camera = new THREE.PerspectiveCamera(36, W / H, 0.05, 40);
  scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x202834, 1.38));

  const keyLight = new THREE.DirectionalLight(0xfff4e6, 2.75);
  keyLight.position.set(2.5, 3.1, 3.3);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  scene.add(keyLight);

  const coolFill = new THREE.DirectionalLight(0x8ee4ff, 1.25);
  coolFill.position.set(-2.5, 0.8, 1.9);
  scene.add(coolFill);

  const rimLight = new THREE.DirectionalLight(0xffcf9e, 2.35);
  scene.add(rimLight);

  const magnetGlow = new THREE.PointLight(0xff6b3d, 0.0, 2.2, 1.8);
  magnetGlow.position.set(0.55, 0.08, 0.38);
  scene.add(magnetGlow);

  const post = makePost(renderer, scene, camera, W, H, { ssaa: 1.25, ao: true, aoRadius: 0.20, aoAmt: 0.65 });
  post.bloom.strength = 0.28;
  post.bloom.threshold = 1.15;
  post.dof.aper = 1.8;
  post.dof.maxCoc = 6;

  return { renderer, scene, camera, rimLight, magnetGlow, post };
}
