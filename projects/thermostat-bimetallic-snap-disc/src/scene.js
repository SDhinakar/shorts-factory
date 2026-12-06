// Three.js studio lighting (warm amber thermostat workshop + crisp silver highlights)
import * as THREE from 'three';
import { makePost } from '/core/three/post.js';

export function createStudioScene(canvas, W, H) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'high-performance' });
  renderer.setSize(W, H, false);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.25;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(256, 200, 20, 256, 256, 360);
  g.addColorStop(0, '#44352e');
  g.addColorStop(0.55, '#251c18');
  g.addColorStop(1, '#140e0c');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  scene.background = tex;

  const camera = new THREE.PerspectiveCamera(36, W / H, 0.05, 40);
  scene.add(new THREE.HemisphereLight(0xfff1e4, 0x261c18, 1.40));

  const keyLight = new THREE.DirectionalLight(0xfff4e0, 2.8);
  keyLight.position.set(2.4, 3.2, 3.3);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xb8d4ee, 1.22);
  fillLight.position.set(-2.5, 1.0, 2.0);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xffcf9e, 2.35);
  scene.add(rimLight);

  const arcGlow = new THREE.PointLight(0xff6b3d, 0.4, 2.4, 1.6);
  arcGlow.position.set(0.35, -0.05, 0.35);
  scene.add(arcGlow);

  const post = makePost(renderer, scene, camera, W, H, { ssaa: 1.25, ao: true, aoRadius: 0.20, aoAmt: 0.65 });
  post.bloom.strength = 0.28;
  post.bloom.threshold = 1.15;
  post.dof.aper = 1.8;
  post.dof.maxCoc = 6;

  return { renderer, scene, camera, rimLight, arcGlow, post };
}
