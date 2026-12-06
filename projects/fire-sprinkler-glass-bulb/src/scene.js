// Three.js studio lighting (warm brass & thermal crimson studio tone)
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
  g.addColorStop(0, '#382a28');
  g.addColorStop(0.55, '#1e1618');
  g.addColorStop(1, '#0c0b0e');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  scene.background = tex;

  const camera = new THREE.PerspectiveCamera(34, W / H, 0.05, 40);
  scene.add(new THREE.HemisphereLight(0xfbe8d8, 0x262630, 1.35));

  const keyLight = new THREE.DirectionalLight(0xfff1e0, 2.8);
  keyLight.position.set(2.2, 2.8, 3.2);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xaad0ff, 1.15);
  fillLight.position.set(-2.6, 0.9, 1.8);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xffcda3, 2.4);
  scene.add(rimLight);

  const thermalGlow = new THREE.PointLight(0xff4422, 0.0, 2.6, 1.4);
  thermalGlow.position.set(0.0, -0.25, 0.75);
  scene.add(thermalGlow);

  const post = makePost(renderer, scene, camera, W, H, { ssaa: 1.25, ao: true, aoRadius: 0.20, aoAmt: 0.65 });
  post.bloom.strength = 0.30;
  post.bloom.threshold = 1.12;
  post.dof.aper = 1.8;
  post.dof.maxCoc = 6;

  return { renderer, scene, camera, rimLight, thermalGlow, post };
}
