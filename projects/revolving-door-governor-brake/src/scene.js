// Three.js studio lighting (architectural teal lobby + brushed brass highlights)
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
  g.addColorStop(0, '#32444a');
  g.addColorStop(0.55, '#1b262a');
  g.addColorStop(1, '#0e1418');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  scene.background = tex;

  const camera = new THREE.PerspectiveCamera(36, W / H, 0.05, 40);
  scene.add(new THREE.HemisphereLight(0xe4f5ff, 0x202a2e, 1.40));

  const keyLight = new THREE.DirectionalLight(0xfff4e2, 2.8);
  keyLight.position.set(2.4, 3.2, 3.4);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0x9bd6eb, 1.25);
  fillLight.position.set(-2.5, 1.0, 2.0);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xffcf9e, 2.35);
  scene.add(rimLight);

  const brakeGlow = new THREE.PointLight(0xff6b3d, 0.25, 2.5, 1.6);
  brakeGlow.position.set(0.0, -0.38, 0.45);
  scene.add(brakeGlow);

  const post = makePost(renderer, scene, camera, W, H, { ssaa: 1.25, ao: true, aoRadius: 0.20, aoAmt: 0.65 });
  post.bloom.strength = 0.28;
  post.bloom.threshold = 1.15;
  post.dof.aper = 1.8;
  post.dof.maxCoc = 6;

  return { renderer, scene, camera, rimLight, brakeGlow, post };
}
