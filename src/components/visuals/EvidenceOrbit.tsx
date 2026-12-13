import { useEffect, useRef, useState } from 'react';
import { Network } from 'lucide-react';

/** Decorative network: it never represents analysis results or measured evidence. */
export function EvidenceOrbit() {
  const host = useRef<HTMLDivElement>(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let stopped = false;
    let cleanup = () => {};
    import('three').then(THREE => {
      if (stopped || !host.current) return;
      const element = host.current;
      let renderer: InstanceType<typeof THREE.WebGLRenderer>;
      try { renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true }); } catch { return; }
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
      const scene = new THREE.Scene();
      const camera = new THREE.PerspectiveCamera(38, 1, .1, 50); camera.position.z = 6.3;
      const group = new THREE.Group(); scene.add(group);
      const geometry = new THREE.IcosahedronGeometry(1.45, 1);
      const edges = new THREE.EdgesGeometry(geometry);
      const linesMaterial = new THREE.LineBasicMaterial({color: 0x4784ed, transparent: true, opacity: .28});
      group.add(new THREE.LineSegments(edges, linesMaterial));
      const dotGeometry = new THREE.SphereGeometry(.042, 8, 8);
      const dotMaterial = new THREE.MeshBasicMaterial({color: 0x2563eb});
      const positions = geometry.getAttribute('position'); const seen = new Set<string>();
      for (let i = 0; i < positions.count; i++) {
        const point = new THREE.Vector3().fromBufferAttribute(positions, i); const key = point.toArray().join(',');
        if (seen.has(key)) continue; seen.add(key);
        const dot = new THREE.Mesh(dotGeometry, dotMaterial); dot.position.copy(point); group.add(dot);
      }
      const coreGeometry = new THREE.IcosahedronGeometry(.65, 0);
      const coreMaterial = new THREE.MeshNormalMaterial({flatShading: true});
      const core = new THREE.Mesh(coreGeometry, new THREE.MeshBasicMaterial({color:0x2563eb, wireframe:true}));
      group.add(core);
      const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
      let visible = true;
      const render = () => renderer.render(scene, camera);
      const resize = new ResizeObserver(() => {const w = element.clientWidth, h = element.clientHeight; if (!w || !h) return; renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); render();});
      resize.observe(element);
      const visibility = new IntersectionObserver(entries => {visible = entries[0].isIntersecting;}); visibility.observe(element);
      renderer.setAnimationLoop(time => {if (visible && !document.hidden && !reduceMotion.matches) {group.rotation.y = time * .00012; group.rotation.x = .22; render();}});
      element.appendChild(renderer.domElement); setReady(true);
      cleanup = () => {resize.disconnect(); visibility.disconnect(); renderer.setAnimationLoop(null); geometry.dispose(); edges.dispose(); dotGeometry.dispose(); dotMaterial.dispose(); linesMaterial.dispose(); coreGeometry.dispose(); core.material.dispose(); coreMaterial.dispose(); renderer.dispose(); renderer.domElement.remove();};
    }).catch(() => {});
    return () => {stopped = true; cleanup();};
  }, []);
  return <div className="hero-orbit" aria-hidden="true"><div ref={host} className="absolute inset-0" />{!ready && <Network className="absolute inset-0 m-auto h-32 w-32 text-blue-200"/>}<span className="absolute bottom-2 left-0 right-0 text-center text-[10px] uppercase tracking-[.2em] text-blue-400">Connected perspectives. Clearer context.</span></div>;
}
