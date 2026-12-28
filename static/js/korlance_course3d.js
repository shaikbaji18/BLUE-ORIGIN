/* Themed 3D Geometry Renderer for Dynamic Course / Domain Hero */
(function () {
  if (window.__korlanceCourse3DInit) return;
  window.__korlanceCourse3DInit = true;

  function bootCourse3D() {
    const canvas = document.getElementById('courseHero3dCanvas');
    if (!canvas || typeof THREE === 'undefined') return;

    let renderer;
    try {
      renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
    } catch (_) {
      return;
    }

    const theme = canvas.dataset.theme3d || 'icosahedron';
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(48, canvas.clientWidth / Math.max(1, canvas.clientHeight), 0.1, 100);
    camera.position.z = 5.6;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);

    let geometry;
    switch (theme) {
      case 'torus_knot':
        geometry = new THREE.TorusKnotGeometry(1.35, 0.36, 96, 16);
        break;
      case 'octahedron':
        geometry = new THREE.OctahedronGeometry(1.85, 1);
        break;
      case 'dodecahedron':
        geometry = new THREE.DodecahedronGeometry(1.75, 0);
        break;
      case 'torus':
        geometry = new THREE.TorusGeometry(1.55, 0.42, 16, 64);
        break;
      case 'sphere':
        geometry = new THREE.SphereGeometry(1.75, 24, 18);
        break;
      default:
        geometry = new THREE.IcosahedronGeometry(1.78, 1);
    }

    const mat = new THREE.MeshBasicMaterial({
      color: 0x0070F8,
      wireframe: true,
      transparent: true,
      opacity: 0.54,
    });
    const mesh = new THREE.Mesh(geometry, mat);
    scene.add(mesh);

    const halo = new THREE.Mesh(
      new THREE.TorusGeometry(2.35, 0.025, 12, 96),
      new THREE.MeshBasicMaterial({ color: 0x18B0F8, transparent: true, opacity: 0.58 })
    );
    halo.rotation.x = Math.PI / 3;
    scene.add(halo);

    let px = 0, py = 0;
    window.addEventListener('mousemove', (e) => {
      px = (e.clientX / window.innerWidth - 0.5) * 0.7;
      py = (e.clientY / window.innerHeight - 0.5) * 0.5;
    }, { passive: true });

    window.addEventListener('resize', () => {
      const w = canvas.clientWidth;
      const h = Math.max(1, canvas.clientHeight);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h, false);
    });

    function tick() {
      mesh.rotation.y += 0.0032;
      mesh.rotation.x += 0.0016;
      halo.rotation.z -= 0.0025;
      mesh.rotation.y += (px - mesh.rotation.y) * 0.025;
      mesh.rotation.x += (py - mesh.rotation.x) * 0.025;
      renderer.render(scene, camera);
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }
  if (document.readyState === 'complete') bootCourse3D();
  else window.addEventListener('load', bootCourse3D);
})();
