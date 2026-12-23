import * as THREE from "../vendor/three.module.js";

const container = document.getElementById("ro-3d-scene");
const status = document.getElementById("ro3d-status");
const toggleButton = document.getElementById("ro3d-flow-toggle");
const resetButton = document.getElementById("ro3d-reset");
const zoomInButton = document.getElementById("ro3d-zoom-in");
const zoomOutButton = document.getElementById("ro3d-zoom-out");

if (container && status && toggleButton && resetButton) {
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  } catch (error) {
    console.error("La visualisation 3D WebGL n’a pas pu être initialisée.", error);
    status.textContent =
      "La 3D n’est pas disponible dans ce navigateur. Le résumé du procédé reste accessible.";
    status.setAttribute("role", "alert");
  }

  if (renderer) {
    const scene = new THREE.Scene();
    scene.background = new THREE.Color("#e9eceb");
    const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
    const ambientLight = new THREE.HemisphereLight("#ffffff", "#879398", 2.0);
    scene.add(ambientLight);

    const keyLight = new THREE.DirectionalLight("#ffffff", 2.6);
    keyLight.position.set(-5, 10, 7);
    scene.add(keyLight);

    const fillLight = new THREE.DirectionalLight("#d9e7ea", 1.3);
    fillLight.position.set(6, 5, -6);
    scene.add(fillLight);

    const materials = {
      steel: new THREE.MeshStandardMaterial({
        color: "#c5cece",
        metalness: 0.62,
        roughness: 0.36,
      }),
      lightSteel: new THREE.MeshStandardMaterial({
        color: "#e1e5e3",
        metalness: 0.48,
        roughness: 0.4,
      }),
      darkSteel: new THREE.MeshStandardMaterial({
        color: "#465158",
        metalness: 0.48,
        roughness: 0.4,
      }),
      blue: new THREE.MeshStandardMaterial({
        color: "#287e9b",
        metalness: 0.16,
        roughness: 0.34,
      }),
      cyan: new THREE.MeshStandardMaterial({
        color: "#20a8c3",
        metalness: 0.1,
        roughness: 0.32,
      }),
      orange: new THREE.MeshStandardMaterial({
        color: "#e38a16",
        metalness: 0.12,
        roughness: 0.38,
      }),
      frame: new THREE.MeshStandardMaterial({
        color: "#8e9b9e",
        metalness: 0.55,
        roughness: 0.42,
      }),
      cabinet: new THREE.MeshStandardMaterial({
        color: "#c8ccca",
        metalness: 0.2,
        roughness: 0.55,
      }),
      glass: new THREE.MeshStandardMaterial({
        color: "#547178",
        metalness: 0.12,
        roughness: 0.28,
      }),
      water: new THREE.MeshStandardMaterial({
        color: "#39b5d1",
        transparent: true,
        opacity: 0.76,
        roughness: 0.2,
      }),
    };
    const indicatorGreen = new THREE.MeshBasicMaterial({ color: "#48a85b" });
    const indicatorRed = new THREE.MeshBasicMaterial({ color: "#c74c38" });

    function addBox(width, height, depth, material, x, y, z) {
      const mesh = new THREE.Mesh(
        new THREE.BoxGeometry(width, height, depth),
        material,
      );
      mesh.position.set(x, y, z);
      scene.add(mesh);
      return mesh;
    }

    function addCylinder(
      radiusTop,
      radiusBottom,
      height,
      material,
      x,
      y,
      z,
      segments = 28,
    ) {
      const mesh = new THREE.Mesh(
        new THREE.CylinderGeometry(
          radiusTop,
          radiusBottom,
          height,
          segments,
        ),
        material,
      );
      mesh.position.set(x, y, z);
      scene.add(mesh);
      return mesh;
    }

    function addVerticalVessel(x, z, radius, height, material) {
      const baseY = 0.35;
      addCylinder(
        radius,
        radius,
        height,
        material,
        x,
        baseY + height / 2,
        z,
        32,
      );
      const dome = new THREE.Mesh(
        new THREE.SphereGeometry(
          radius,
          32,
          16,
          0,
          Math.PI * 2,
          0,
          Math.PI / 2,
        ),
        material,
      );
      dome.position.set(x, baseY + height, z);
      scene.add(dome);
      const bottomRing = new THREE.Mesh(
        new THREE.TorusGeometry(radius * 0.98, 0.035, 8, 32),
        materials.darkSteel,
      );
      bottomRing.rotation.x = Math.PI / 2;
      bottomRing.position.set(x, baseY + 0.08, z);
      scene.add(bottomRing);
      addCylinder(
        0.11,
        0.11,
        0.22,
        materials.darkSteel,
        x,
        baseY + height + radius + 0.08,
        z,
        16,
      );
      for (const dx of [-radius * 0.62, radius * 0.62]) {
        for (const dz of [-radius * 0.62, radius * 0.62]) {
          addCylinder(
            0.045,
            0.045,
            0.32,
            materials.darkSteel,
            x + dx,
            0.19,
            z + dz,
            12,
          );
        }
      }
    }

    function makePipe(points, material, radius = 0.045) {
      const curve = new THREE.CatmullRomCurve3(
        points.map(([x, y, z]) => new THREE.Vector3(x, y, z)),
      );
      const pipe = new THREE.Mesh(
        new THREE.TubeGeometry(curve, 56, radius, 10, false),
        material,
      );
      scene.add(pipe);
      return curve;
    }

    addBox(10.8, 0.12, 4.1, materials.frame, 0, 0.11, 0);
    for (const z of [-1.9, 1.9]) {
      addBox(10.6, 0.16, 0.14, materials.darkSteel, 0, 0.25, z);
    }
    for (const x of [-5.15, -3.0, -0.8, 1.5, 3.8, 5.15]) {
      addBox(0.14, 0.16, 3.7, materials.darkSteel, x, 0.25, 0);
    }

    addVerticalVessel(-4.25, 0, 0.78, 2.05, materials.lightSteel);
    addCylinder(0.31, 0.31, 0.16, materials.darkSteel, -4.25, 2.52, 0);
    for (const z of [-0.68, 0, 0.68]) {
      addVerticalVessel(-2.65, z, 0.23, 1.52, materials.steel);
      addCylinder(
        0.26,
        0.26,
        0.09,
        materials.darkSteel,
        -2.65,
        1.92,
        z,
        20,
      );
    }

    addBox(1.25, 0.12, 0.82, materials.darkSteel, -1.15, 0.39, 0);
    addBox(0.56, 0.48, 0.52, materials.darkSteel, -1.42, 0.7, 0);
    const highPressurePump = addCylinder(
      0.25,
      0.25,
      0.72,
      materials.blue,
      -0.92,
      0.72,
      0,
      24,
    );
    highPressurePump.rotation.z = Math.PI / 2;
    const pumpCoupling = addCylinder(
      0.16,
      0.16,
      0.14,
      materials.lightSteel,
      -0.51,
      0.72,
      0,
      20,
    );
    pumpCoupling.rotation.z = Math.PI / 2;

    for (const x of [-0.12, 2.92]) {
      for (const z of [-1.12, 1.12]) {
        addBox(0.09, 2.05, 0.09, materials.frame, x, 1.35, z);
      }
    }
    for (const y of [0.48, 2.33]) {
      addBox(3.12, 0.09, 0.09, materials.frame, 1.4, y, -1.12);
      addBox(3.12, 0.09, 0.09, materials.frame, 1.4, y, 1.12);
      addBox(0.09, 0.09, 2.24, materials.frame, -0.12, y, 0);
      addBox(0.09, 0.09, 2.24, materials.frame, 2.92, y, 0);
    }
    for (const y of [1.02, 1.48, 1.94]) {
      for (const z of [-0.65, 0.65]) {
        const vessel = addCylinder(
          0.15,
          0.15,
          2.72,
          materials.lightSteel,
          1.4,
          y,
          z,
          32,
        );
        vessel.rotation.z = Math.PI / 2;
        for (const x of [0.04, 2.76]) {
          const collar = new THREE.Mesh(
            new THREE.TorusGeometry(0.155, 0.025, 8, 28),
            materials.blue,
          );
          collar.rotation.y = Math.PI / 2;
          collar.position.set(x, y, z);
          scene.add(collar);
        }
      }
    }

    for (const [x, z] of [[0.0, 1.48], [1.0, 1.48]]) {
      addBox(0.72, 1.0, 0.58, materials.cabinet, x, 0.88, z);
      addBox(0.34, 0.2, 0.035, materials.glass, x, 1.12, z + 0.31);
      addBox(0.12, 0.08, 0.035, indicatorGreen, x - 0.19, 0.84, z + 0.31);
      addBox(0.12, 0.08, 0.035, indicatorRed, x + 0.19, 0.84, z + 0.31);
      addBox(0.8, 0.08, 0.68, materials.darkSteel, x, 0.36, z);
    }

    addVerticalVessel(3.55, -1.22, 0.43, 1.46, materials.orange);
    addVerticalVessel(4.58, -1.22, 0.43, 1.46, materials.orange);
    addVerticalVessel(4.55, 1.22, 0.56, 1.72, materials.lightSteel);
    for (const x of [3.55, 4.58]) {
      addBox(0.5, 0.09, 0.42, materials.darkSteel, x - 0.52, 0.38, -0.63);
      addBox(0.25, 0.34, 0.28, materials.darkSteel, x - 0.52, 0.59, -0.63);
      const dosingHead = addCylinder(
        0.11,
        0.11,
        0.32,
        materials.blue,
        x - 0.32,
        0.6,
        -0.63,
        20,
      );
      dosingHead.rotation.z = Math.PI / 2;
    }

    const gaugeBody = addCylinder(
      0.14,
      0.14,
      0.08,
      materials.darkSteel,
      -0.2,
      1.42,
      0.34,
      24,
    );
    gaugeBody.rotation.x = Math.PI / 2;
    const gaugeFace = addCylinder(
      0.115,
      0.115,
      0.025,
      materials.lightSteel,
      -0.2,
      1.42,
      0.4,
      24,
    );
    gaugeFace.rotation.x = Math.PI / 2;
    addBox(0.018, 0.075, 0.025, materials.darkSteel, -0.2, 1.45, 0.42);

    makePipe(
      [
        [3.55, 0.78, -1.22],
        [3.25, 0.62, -1.12],
        [2.85, 0.58, -0.9],
        [2.35, 0.66, -0.55],
        [1.0, 0.72, -0.45],
      ],
      materials.orange,
      0.025,
    );
    makePipe(
      [
        [4.58, 0.78, -1.22],
        [4.25, 0.55, -1.08],
        [3.85, 0.52, -0.9],
        [3.15, 0.58, -0.72],
        [2.2, 0.68, -0.55],
      ],
      materials.orange,
      0.025,
    );

    const flowPaths = [
      {
        curve: makePipe(
          [
            [-3.5, 0.62, 0],
            [-3.12, 0.62, 0],
            [-2.98, 1.92, 0],
            [-2.62, 2.08, 0],
            [-2.28, 1.92, 0],
            [-2.12, 0.66, 0],
            [-1.55, 0.62, 0],
            [-1.18, 0.62, 0],
            [-0.86, 0.82, 0],
            [-0.22, 0.82, 0],
            [0.05, 1.02, 0],
          ],
          materials.blue,
          0.055,
        ),
        material: materials.blue,
        particleCount: 8,
      },
      {
        curve: makePipe(
          [
            [2.78, 2.02, 0],
            [3.08, 2.22, 0],
            [3.55, 2.22, 0],
            [3.9, 2.37, 0.24],
            [4.24, 2.35, 0.65],
            [4.55, 2.18, 1.22],
          ],
          materials.cyan,
          0.05,
        ),
        material: materials.cyan,
        particleCount: 5,
      },
      {
        curve: makePipe(
          [
            [2.78, 0.96, 0],
            [3.1, 0.92, 0],
            [3.48, 0.75, 0.12],
            [4.0, 0.62, 0.42],
            [4.8, 0.45, 0.92],
          ],
          materials.orange,
          0.05,
        ),
        material: materials.orange,
        particleCount: 5,
      },
    ];

    const particles = [];
    for (const path of flowPaths) {
      for (let index = 0; index < path.particleCount; index += 1) {
        const particle = new THREE.Mesh(
          new THREE.SphereGeometry(0.09, 12, 12),
          path.material,
        );
        scene.add(particle);
        particles.push({
          mesh: particle,
          curve: path.curve,
          offset: index / path.particleCount,
        });
      }
    }

    const center = new THREE.Vector3(0, 1.35, 0);
    let theta = 0.65;
    let phi = 1.0;
    let radius = 12.8;
    let userZoomed = false;
    let animating = !window.matchMedia(
      "(prefers-reduced-motion: reduce)",
    ).matches;
    let pointerDown = false;
    let previousPointer = { x: 0, y: 0 };
    const animationStartTime = performance.now();

    function updateCamera() {
      const spherical = new THREE.Spherical(radius, phi, theta);
      camera.position.setFromSpherical(spherical).add(center);
      camera.lookAt(center);
    }

    function fitRadius() {
      const verticalHalfFov = THREE.MathUtils.degToRad(camera.fov / 2);
      const horizontalHalfView = Math.tan(verticalHalfFov) * camera.aspect;
      return Math.max(12.8, 5.6 / horizontalHalfView);
    }

    function resize() {
      const bounds = container.getBoundingClientRect();
      const width = Math.max(1, bounds.width);
      const height = Math.max(1, bounds.height);
      renderer.setSize(width, height, false);
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      if (!userZoomed) radius = fitRadius();
      updateCamera();
    }

    function renderFrame() {
      const elapsed = (performance.now() - animationStartTime) / 1000;
      if (animating) {
        for (const particle of particles) {
          const progress = (elapsed * 0.08 + particle.offset) % 1;
          particle.mesh.position.copy(particle.curve.getPointAt(progress));
        }
      }
      renderer.render(scene, camera);
      window.requestAnimationFrame(renderFrame);
    }

    function updateAnimationButton() {
      toggleButton.setAttribute("aria-pressed", String(animating));
      toggleButton.textContent = animating
        ? "Mettre en pause le flux"
        : "Lancer l’animation du flux";
    }

    function changeZoom(amount) {
      userZoomed = true;
      radius = THREE.MathUtils.clamp(radius + amount, 6.5, 26);
      updateCamera();
    }

    container.replaceChildren(renderer.domElement, status);
    renderer.domElement.setAttribute("aria-hidden", "true");
    status.textContent =
      "Modèle prêt. Faites glisser pour pivoter; les commandes de zoom sont disponibles.";
    renderer.domElement.addEventListener("pointerdown", (event) => {
      pointerDown = true;
      previousPointer = { x: event.clientX, y: event.clientY };
      renderer.domElement.setPointerCapture(event.pointerId);
    });
    renderer.domElement.addEventListener("pointermove", (event) => {
      if (!pointerDown) return;
      theta -= (event.clientX - previousPointer.x) * 0.008;
      phi = THREE.MathUtils.clamp(
        phi + (event.clientY - previousPointer.y) * 0.006,
        0.28,
        Math.PI / 2 - 0.08,
      );
      previousPointer = { x: event.clientX, y: event.clientY };
      updateCamera();
    });
    renderer.domElement.addEventListener("pointerup", () => {
      pointerDown = false;
    });
    renderer.domElement.addEventListener("pointercancel", () => {
      pointerDown = false;
    });
    renderer.domElement.addEventListener(
      "wheel",
      (event) => {
        event.preventDefault();
        changeZoom(event.deltaY > 0 ? 0.45 : -0.45);
      },
      { passive: false },
    );
    toggleButton.addEventListener("click", () => {
      animating = !animating;
      updateAnimationButton();
    });
    resetButton.addEventListener("click", () => {
      theta = 0.65;
      phi = 1.0;
      userZoomed = false;
      radius = fitRadius();
      updateCamera();
    });
    zoomInButton?.addEventListener("click", () => changeZoom(-1));
    zoomOutButton?.addEventListener("click", () => changeZoom(1));

    updateAnimationButton();
    resize();
    new ResizeObserver(resize).observe(container);
    renderFrame();
  }
}
