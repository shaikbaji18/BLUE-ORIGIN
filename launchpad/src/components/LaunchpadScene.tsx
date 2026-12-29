import { useMemo, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

interface LaunchpadSceneProps {
  progressRef: React.MutableRefObject<number>;
  isMobile: boolean;
  onWebGLContextLost?: () => void;
}

const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
const smooth = (edge0: number, edge1: number, x: number) => {
  const t = clamp01((x - edge0) / (edge1 - edge0));
  return t * t * (3 - 2 * t);
};
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

function seededRandom(seed: number) {
  let s = seed % 2147483647;
  if (s <= 0) s += 2147483646;
  return () => {
    s = (s * 16807) % 2147483647;
    return (s - 1) / 2147483646;
  };
}

interface SceneContentProps {
  progressRef: React.MutableRefObject<number>;
  isMobile: boolean;
}

/**
 * Pure Three.js low-poly 3D student story (no fragile drei wrappers).
 * Smoothly reversible on scroll:
 * 1. College walk (hoodie + backpack + campus)
 * 2. Backpack throw (swings & spins toward camera)
 * 3. Backpack turns to cyan dust & reforms into office bag in hand
 * 4. Hoodie morphs into smart office wear via glowing cyan scan ring + laptop, code screens, ID badge
 * 5. Trophy & offer letter rise up
 * 6. Jump with both arms raised + cyan & amber confetti
 * Portal zoom ring grows from center as camera flies through between stages.
 */
function SceneContent({ progressRef, isMobile }: SceneContentProps) {
  const characterRef = useRef<THREE.Group>(null);
  const bodyMatRef = useRef<THREE.MeshStandardMaterial>(null);
  const leftSleeveMatRef = useRef<THREE.MeshStandardMaterial>(null);
  const rightSleeveMatRef = useRef<THREE.MeshStandardMaterial>(null);
  const collarRef = useRef<THREE.Mesh>(null);
  const tieRef = useRef<THREE.Mesh>(null);
  const headRef = useRef<THREE.Group>(null);
  const leftArmRef = useRef<THREE.Group>(null);
  const rightArmRef = useRef<THREE.Group>(null);
  const leftLegRef = useRef<THREE.Group>(null);
  const rightLegRef = useRef<THREE.Group>(null);

  const backpackRef = useRef<THREE.Group>(null);
  const officeBagRef = useRef<THREE.Group>(null);
  const campusRef = useRef<THREE.Group>(null);
  const evoRingRef = useRef<THREE.Mesh>(null);
  const laptopRef = useRef<THREE.Group>(null);
  const screenLeftRef = useRef<THREE.Group>(null);
  const screenRightRef = useRef<THREE.Group>(null);
  const idBadgeRef = useRef<THREE.Group>(null);
  const achievementRef = useRef<THREE.Group>(null);
  const portalRingRef = useRef<THREE.Mesh>(null);
  const portalInnerRef = useRef<THREE.Mesh>(null);

  const morphParticlesRef = useRef<THREE.Points>(null);
  const confettiRef = useRef<THREE.InstancedMesh>(null);

  const particleCount = isMobile ? 160 : 340;
  const confettiCount = isMobile ? 52 : 110;

  // Precomputed dust burst -> office bag target positions
  const particleData = useMemo(() => {
    const rng = seededRandom(4207);
    const positions = new Float32Array(particleCount * 3);
    const burstDirs = new Float32Array(particleCount * 3);
    const bagTargets = new Float32Array(particleCount * 3);
    const colors = new Float32Array(particleCount * 3);
    const c1 = new THREE.Color('#22d3ee');
    const c2 = new THREE.Color('#67e8f9');
    const c3 = new THREE.Color('#ffffff');

    for (let i = 0; i < particleCount; i++) {
      const theta = rng() * Math.PI * 2;
      const phi = Math.acos(2 * rng() - 1);
      const radius = 0.9 + rng() * 2.4;

      burstDirs[i * 3] = Math.sin(phi) * Math.cos(theta) * radius;
      burstDirs[i * 3 + 1] = Math.cos(phi) * radius * 0.8;
      burstDirs[i * 3 + 2] = Math.sin(phi) * Math.sin(theta) * radius * 0.85;

      bagTargets[i * 3] = (rng() - 0.5) * 0.62;
      bagTargets[i * 3 + 1] = (rng() - 0.5) * 0.44;
      bagTargets[i * 3 + 2] = (rng() - 0.5) * 0.18;

      const pick = rng();
      const col = pick < 0.5 ? c1 : pick < 0.82 ? c2 : c3;
      colors[i * 3] = col.r;
      colors[i * 3 + 1] = col.g;
      colors[i * 3 + 2] = col.b;
    }

    return { positions, burstDirs, bagTargets, colors };
  }, [particleCount]);

  // Precomputed confetti items
  const confettiData = useMemo(() => {
    const rng = seededRandom(9911);
    const dummy = new THREE.Object3D();
    const cCyan = new THREE.Color('#22d3ee');
    const cAmber = new THREE.Color('#fbbf24');
    const items = Array.from({ length: confettiCount }, (_, i) => ({
      angle: rng() * Math.PI * 2,
      speed: 1.5 + rng() * 3.0,
      height: 1.8 + rng() * 2.8,
      rotSpeedX: (rng() - 0.5) * 10,
      rotSpeedY: (rng() - 0.5) * 10,
      scale: 0.075 + rng() * 0.075,
      color: i % 3 === 0 ? cAmber : cCyan,
      phase: rng() * Math.PI * 2,
    }));
    return { dummy, items };
  }, [confettiCount]);

  const hoodieColor = useMemo(() => new THREE.Color('#3b82f6'), []);
  const officeColor = useMemo(() => new THREE.Color('#0f172a'), []);
  const tempColor = useMemo(() => new THREE.Color(), []);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    const t = state.clock.getElapsedTime();
    const p = clamp01(progressRef.current);

    // Portal zoom ring between every stage + final portal fly-through
    const transitions = [0.18, 0.36, 0.52, 0.7, 0.86];
    let portalStrength = 0;
    for (let i = 0; i < transitions.length; i++) {
      const dist = Math.abs(p - transitions[i]);
      if (dist < 0.06) {
        portalStrength = Math.max(portalStrength, Math.cos((dist / 0.06) * (Math.PI / 2)));
      }
    }
    const finalZoom = smooth(0.92, 1.0, p);

    // Camera flies gently through the glowing cyan portal ring
    const targetZ =
      lerp(5.8, 4.35, portalStrength) +
      (finalZoom > 0 ? lerp(0, -1.9, finalZoom) : 0);
    state.camera.position.z = lerp(state.camera.position.z, targetZ, Math.min(1, dt * 7));
    state.camera.position.y = lerp(
      state.camera.position.y,
      0.5 + Math.sin(t * 0.9) * 0.06,
      Math.min(1, dt * 5),
    );
    state.camera.lookAt(0, 0.15, 0);

    if (portalRingRef.current && portalInnerRef.current) {
      const ringActive = Math.max(portalStrength, finalZoom);
      const scale = finalZoom > 0 ? lerp(0.8, 7.2, finalZoom) : lerp(0.35, 3.1, portalStrength);
      portalRingRef.current.visible = ringActive > 0.02;
      portalInnerRef.current.visible = ringActive > 0.02;
      portalRingRef.current.scale.setScalar(scale);
      portalInnerRef.current.scale.setScalar(scale * 0.93);
      portalRingRef.current.rotation.z = t * 1.1;
      (portalRingRef.current.material as THREE.MeshBasicMaterial).opacity = ringActive * 0.92;
      (portalInnerRef.current.material as THREE.MeshBasicMaterial).opacity = ringActive * 0.55;
    }

    // Stage blends
    const walkPhase = 1 - smooth(0.18, 0.3, p);
    const evoSweep = smooth(0.52, 0.66, p);
    const workProps = smooth(0.58, 0.7, p);
    const achievePhase = smooth(0.7, 0.84, p);
    const celebratePhase = smooth(0.86, 0.96, p);

    // 1. Character root motion (large, clear, alive with idle breathing)
    if (characterRef.current) {
      const idleBreath = Math.sin(t * 2.1) * 0.04;
      const walkBob = walkPhase > 0.05 ? Math.abs(Math.sin(t * 6.0)) * 0.11 * walkPhase : 0;
      const jumpArc = celebratePhase > 0 ? Math.abs(Math.sin(t * 5.2)) * 0.72 * celebratePhase : 0;
      const turnY =
        p < 0.18
          ? lerp(-0.28, 0.14, smooth(0, 0.18, p))
          : p < 0.36
            ? lerp(0.14, 0.48, smooth(0.18, 0.28, p))
            : lerp(0.48, 0.0, smooth(0.28, 0.46, p));

      characterRef.current.position.y = -0.92 + idleBreath + walkBob + jumpArc;
      characterRef.current.rotation.y =
        turnY + Math.sin(t * 0.9) * 0.08 + celebratePhase * Math.sin(t * 3.2) * 0.15;
    }

    // 2. Hoodie -> Smart office wear morph
    tempColor.copy(hoodieColor).lerp(officeColor, evoSweep);
    if (bodyMatRef.current) bodyMatRef.current.color.copy(tempColor);
    if (leftSleeveMatRef.current) leftSleeveMatRef.current.color.copy(tempColor);
    if (rightSleeveMatRef.current) rightSleeveMatRef.current.color.copy(tempColor);
    if (collarRef.current) {
      collarRef.current.visible = evoSweep > 0.22;
      collarRef.current.scale.setScalar(smooth(0.22, 0.6, evoSweep));
    }
    if (tieRef.current) {
      tieRef.current.visible = evoSweep > 0.32;
      tieRef.current.scale.setScalar(smooth(0.32, 0.72, evoSweep));
    }

    // 3. Arms & legs articulation
    const walkSwing = Math.sin(t * 6.0) * 0.55 * walkPhase;
    const idleArm = Math.sin(t * 2.1) * 0.06;
    if (leftLegRef.current && rightLegRef.current) {
      leftLegRef.current.rotation.x = walkSwing - celebratePhase * 0.26;
      rightLegRef.current.rotation.x = -walkSwing + celebratePhase * 0.26;
    }
    if (leftArmRef.current && rightArmRef.current) {
      const throwSwing =
        p > 0.17 && p < 0.36
          ? Math.sin(smooth(0.17, 0.32, p) * Math.PI) * -1.65
          : 0;
      const officeHold = smooth(0.42, 0.55, p) * (1 - celebratePhase) * -0.2;
      const celebrateLift = celebratePhase * -2.7;

      leftArmRef.current.rotation.x = -walkSwing * 0.8 + idleArm + celebrateLift;
      leftArmRef.current.rotation.z = lerp(0.12, 0.45, celebratePhase);

      rightArmRef.current.rotation.x = walkSwing * 0.8 - idleArm + throwSwing + officeHold + celebrateLift;
      rightArmRef.current.rotation.z = lerp(-0.12, -0.45, celebratePhase);
    }
    if (headRef.current) {
      headRef.current.rotation.x = Math.sin(t * 1.6) * 0.05;
      headRef.current.rotation.y = Math.sin(t * 0.95) * 0.1;
    }

    // 4. Campus background sliding smoothly
    if (campusRef.current) {
      const campusFade = 1 - smooth(0.24, 0.42, p);
      campusRef.current.visible = campusFade > 0.02;
      campusRef.current.position.x = -((p * 10) % 3.0) * 0.65;
      campusRef.current.position.y = lerp(0, -1.7, 1 - campusFade);
      campusRef.current.scale.setScalar(lerp(0.6, 1.0, campusFade));
    }

    // 5. Backpack throw & spin toward camera
    if (backpackRef.current) {
      const bpProgress = smooth(0.19, 0.33, p);
      const bpBurst = smooth(0.31, 0.36, p);
      backpackRef.current.visible = bpBurst < 0.98;

      if (bpProgress <= 0.001) {
        backpackRef.current.position.set(0, 1.12, -0.38);
        backpackRef.current.rotation.set(0, 0, 0);
        backpackRef.current.scale.setScalar(1);
      } else {
        backpackRef.current.position.set(
          lerp(0.22, 0.65, bpProgress),
          lerp(1.12, 1.65, Math.sin(bpProgress * Math.PI)) - bpProgress * 0.25,
          lerp(-0.38, 2.8, bpProgress),
        );
        backpackRef.current.rotation.set(bpProgress * Math.PI * 3.8, bpProgress * Math.PI * 2.4, bpProgress * 1.6);
        backpackRef.current.scale.setScalar(Math.max(0.01, (1 - bpBurst) * lerp(1, 1.32, bpProgress)));
      }
    }

    // 6. Cyan dust burst -> reform into office bag
    if (morphParticlesRef.current) {
      const showParticles = p > 0.27 && p < 0.52;
      morphParticlesRef.current.visible = showParticles;
      if (showParticles) {
        const posAttr = morphParticlesRef.current.geometry.attributes.position as THREE.BufferAttribute;
        const burst = smooth(0.28, 0.38, p);
        const reform = smooth(0.39, 0.5, p);

        const originX = 0.62;
        const originY = 0.88;
        const originZ = 1.9;
        const targetBagX = 0.72;
        const targetBagY = -0.25;
        const targetBagZ = 0.16;

        for (let i = 0; i < particleCount; i++) {
          const bx = originX + particleData.burstDirs[i * 3] * burst;
          const by = originY + particleData.burstDirs[i * 3 + 1] * burst;
          const bz = originZ + particleData.burstDirs[i * 3 + 2] * burst;

          const tx = targetBagX + particleData.bagTargets[i * 3];
          const ty = targetBagY + particleData.bagTargets[i * 3 + 1];
          const tz = targetBagZ + particleData.bagTargets[i * 3 + 2];

          posAttr.array[i * 3] = lerp(bx, tx, reform);
          posAttr.array[i * 3 + 1] = lerp(by, ty, reform);
          posAttr.array[i * 3 + 2] = lerp(bz, tz, reform);
        }
        posAttr.needsUpdate = true;
        (morphParticlesRef.current.material as THREE.PointsMaterial).opacity =
          Math.min(smooth(0.27, 0.32, p), 1 - smooth(0.47, 0.52, p));
      }
    }

    // 7. Office bag landing in hand
    if (officeBagRef.current) {
      const bagShow = smooth(0.44, 0.52, p);
      officeBagRef.current.visible = bagShow > 0.02;
      officeBagRef.current.scale.setScalar(bagShow);
      officeBagRef.current.position.set(
        0.72,
        lerp(0.6, 0.42, bagShow) +
          Math.sin(t * 2.1) * 0.04 +
          (celebratePhase > 0 ? Math.abs(Math.sin(t * 5.2)) * 0.72 * celebratePhase : 0),
        0.16,
      );
      officeBagRef.current.rotation.z = Math.sin(t * 1.8) * 0.06;
    }

    // 8. Evolution ring sweeping over body
    if (evoRingRef.current) {
      const ringVis = p > 0.5 && p < 0.72;
      evoRingRef.current.visible = ringVis;
      if (ringVis) {
        const sweep = smooth(0.51, 0.67, p);
        evoRingRef.current.position.y = lerp(-1.05, 1.75, sweep);
        const opacity = Math.sin(sweep * Math.PI);
        (evoRingRef.current.material as THREE.MeshBasicMaterial).opacity = opacity * 0.95;
        evoRingRef.current.scale.setScalar(lerp(0.95, 1.38, opacity));
      }
    }

    // 9. Laptop, floating code screens, ID badge
    if (laptopRef.current) {
      laptopRef.current.visible = workProps > 0.02;
      laptopRef.current.scale.setScalar(workProps * (1 - celebratePhase * 0.18));
      laptopRef.current.position.y = lerp(-0.2, 0.35, workProps) + Math.sin(t * 1.7) * 0.07;
    }
    if (screenLeftRef.current) {
      screenLeftRef.current.visible = workProps > 0.02;
      screenLeftRef.current.scale.setScalar(workProps);
      screenLeftRef.current.position.y = 1.25 + Math.sin(t * 1.9) * 0.09;
      screenLeftRef.current.rotation.y = 0.3 + Math.sin(t * 0.7) * 0.1;
    }
    if (screenRightRef.current) {
      screenRightRef.current.visible = workProps > 0.02;
      screenRightRef.current.scale.setScalar(workProps);
      screenRightRef.current.position.y = 1.18 + Math.cos(t * 1.7) * 0.09;
      screenRightRef.current.rotation.y = -0.34 + Math.cos(t * 0.7) * 0.1;
    }
    if (idBadgeRef.current) {
      idBadgeRef.current.visible = workProps > 0.02;
      idBadgeRef.current.scale.setScalar(workProps);
    }

    // 10. Trophy & offer letter rising up
    if (achievementRef.current) {
      achievementRef.current.visible = achievePhase > 0.02;
      achievementRef.current.scale.setScalar(achievePhase);
      achievementRef.current.position.y = lerp(-1.3, 0.2, achievePhase) + Math.sin(t * 1.9) * 0.06;
    }

    // 11. Celebration cyan + amber confetti
    if (confettiRef.current) {
      const showConfetti = p > 0.85;
      confettiRef.current.visible = showConfetti;
      if (showConfetti) {
        const burstT = smooth(0.85, 0.99, p);
        const { dummy, items } = confettiData;

        for (let i = 0; i < confettiCount; i++) {
          const item = items[i];
          const r = item.speed * burstT * 1.38;
          const x = Math.cos(item.angle) * r;
          const z = Math.sin(item.angle) * r * 0.72;
          const y =
            0.35 +
            Math.sin(burstT * Math.PI) * item.height +
            Math.sin(t * 2.4 + item.phase) * 0.2 -
            burstT * 0.8;

          dummy.position.set(x, y, z);
          dummy.rotation.set(t * item.rotSpeedX + item.phase, t * item.rotSpeedY, item.phase);
          dummy.scale.setScalar(item.scale * Math.min(1, burstT * 2.4));
          dummy.updateMatrix();
          confettiRef.current.setMatrixAt(i, dummy.matrix);
          confettiRef.current.setColorAt(i, item.color);
        }
        confettiRef.current.instanceMatrix.needsUpdate = true;
        if (confettiRef.current.instanceColor) {
          confettiRef.current.instanceColor.needsUpdate = true;
        }
      }
    }
  });

  return (
    <>
      <ambientLight intensity={0.85} />
      <directionalLight position={[4, 7, 6]} intensity={2.0} color="#f8fafc" />
      <pointLight position={[-3.2, 2.2, 4]} intensity={2.8} color="#22d3ee" distance={15} />
      <pointLight position={[3.2, 1.8, 3.2]} intensity={1.8} color="#fbbf24" distance={12} />

      {/* Glowing ground platform */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.78, 0]}>
        <circleGeometry args={[3.8, 48]} />
        <meshBasicMaterial color="#06b6d4" transparent opacity={0.14} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -1.77, 0]}>
        <ringGeometry args={[2.1, 2.26, 48]} />
        <meshBasicMaterial color="#67e8f9" transparent opacity={0.45} />
      </mesh>

      {/* Low-poly Campus (Scene 1) */}
      <group ref={campusRef} position={[0, 0, -2.6]}>
        <mesh position={[-3.0, -0.4, -0.8]}>
          <boxGeometry args={[1.7, 2.6, 1.3]} />
          <meshStandardMaterial color="#1e293b" roughness={0.7} />
        </mesh>
        <mesh position={[-3.0, 1.05, -0.8]}>
          <coneGeometry args={[1.28, 0.62, 4]} />
          <meshStandardMaterial color="#0891b2" roughness={0.5} />
        </mesh>
        <mesh position={[2.8, -0.68, -0.9]}>
          <boxGeometry args={[1.5, 2.0, 1.0]} />
          <meshStandardMaterial color="#0f172a" roughness={0.6} />
        </mesh>
        <group position={[-1.55, -1.18, -0.4]}>
          <mesh position={[0, 0.22, 0]}>
            <cylinderGeometry args={[0.07, 0.09, 0.55, 6]} />
            <meshStandardMaterial color="#475569" />
          </mesh>
          <mesh position={[0, 0.78, 0]}>
            <octahedronGeometry args={[0.46, 0]} />
            <meshStandardMaterial color="#0e7490" roughness={0.8} />
          </mesh>
        </group>
        <group position={[1.55, -1.18, -0.2]}>
          <mesh position={[0, 0.2, 0]}>
            <cylinderGeometry args={[0.06, 0.08, 0.5, 6]} />
            <meshStandardMaterial color="#475569" />
          </mesh>
          <mesh position={[0, 0.72, 0]}>
            <octahedronGeometry args={[0.4, 0]} />
            <meshStandardMaterial color="#155e75" roughness={0.8} />
          </mesh>
        </group>
      </group>

      {/* Stylized Low-Poly Student (large and clearly visible) */}
      <group ref={characterRef} position={[0, -0.92, 0]} scale={1.18}>
        {/* Legs */}
        <group ref={leftLegRef} position={[-0.21, 0.16, 0]}>
          <mesh position={[0, -0.46, 0]}>
            <capsuleGeometry args={[0.13, 0.54, 6, 10]} />
            <meshStandardMaterial color="#1e293b" roughness={0.7} />
          </mesh>
          <mesh position={[0, -0.84, 0.06]}>
            <boxGeometry args={[0.25, 0.15, 0.38]} />
            <meshStandardMaterial color="#22d3ee" roughness={0.35} />
          </mesh>
        </group>
        <group ref={rightLegRef} position={[0.21, 0.16, 0]}>
          <mesh position={[0, -0.46, 0]}>
            <capsuleGeometry args={[0.13, 0.54, 6, 10]} />
            <meshStandardMaterial color="#1e293b" roughness={0.7} />
          </mesh>
          <mesh position={[0, -0.84, 0.06]}>
            <boxGeometry args={[0.25, 0.15, 0.38]} />
            <meshStandardMaterial color="#22d3ee" roughness={0.35} />
          </mesh>
        </group>

        {/* Torso (hoodie -> office blazer) */}
        <mesh position={[0, 0.78, 0]}>
          <boxGeometry args={[0.82, 1.08, 0.48]} />
          <meshStandardMaterial ref={bodyMatRef} color="#3b82f6" roughness={0.58} metalness={0.08} />
        </mesh>

        {/* Smart office shirt collar & cyan tie */}
        <mesh ref={collarRef} position={[0, 1.24, 0.25]} visible={false}>
          <boxGeometry args={[0.32, 0.24, 0.06]} />
          <meshStandardMaterial color="#f8fafc" roughness={0.4} />
        </mesh>
        <mesh ref={tieRef} position={[0, 0.94, 0.27]} visible={false}>
          <boxGeometry args={[0.09, 0.44, 0.04]} />
          <meshStandardMaterial color="#22d3ee" emissive="#22d3ee" emissiveIntensity={0.45} />
        </mesh>

        {/* ID Badge */}
        <group ref={idBadgeRef} position={[0.24, 1.0, 0.28]} visible={false}>
          <mesh>
            <boxGeometry args={[0.18, 0.23, 0.03]} />
            <meshStandardMaterial color="#e0f2fe" emissive="#38bdf8" emissiveIntensity={0.35} />
          </mesh>
          <mesh position={[0, 0.06, 0.02]}>
            <boxGeometry args={[0.12, 0.05, 0.01]} />
            <meshBasicMaterial color="#06b6d4" />
          </mesh>
        </group>

        {/* Arms */}
        <group ref={leftArmRef} position={[-0.54, 1.18, 0]}>
          <mesh position={[0, -0.34, 0]}>
            <capsuleGeometry args={[0.11, 0.48, 6, 10]} />
            <meshStandardMaterial ref={leftSleeveMatRef} color="#3b82f6" roughness={0.58} />
          </mesh>
          <mesh position={[0, -0.68, 0]}>
            <sphereGeometry args={[0.11, 12, 12]} />
            <meshStandardMaterial color="#fcd5b5" roughness={0.48} />
          </mesh>
        </group>

        <group ref={rightArmRef} position={[0.54, 1.18, 0]}>
          <mesh position={[0, -0.34, 0]}>
            <capsuleGeometry args={[0.11, 0.48, 6, 10]} />
            <meshStandardMaterial ref={rightSleeveMatRef} color="#3b82f6" roughness={0.58} />
          </mesh>
          <mesh position={[0, -0.68, 0]}>
            <sphereGeometry args={[0.11, 12, 12]} />
            <meshStandardMaterial color="#fcd5b5" roughness={0.48} />
          </mesh>
        </group>

        {/* Head */}
        <group ref={headRef} position={[0, 1.72, 0]}>
          <mesh>
            <boxGeometry args={[0.56, 0.56, 0.52]} />
            <meshStandardMaterial color="#fcd5b5" roughness={0.46} />
          </mesh>
          <mesh position={[0, 0.25, -0.02]}>
            <boxGeometry args={[0.62, 0.22, 0.56]} />
            <meshStandardMaterial color="#0f172a" roughness={0.7} />
          </mesh>
          <mesh position={[-0.12, 0.02, 0.27]}>
            <sphereGeometry args={[0.044, 10, 10]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          <mesh position={[0.12, 0.02, 0.27]}>
            <sphereGeometry args={[0.044, 10, 10]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
          <mesh position={[0, -0.11, 0.27]}>
            <boxGeometry args={[0.16, 0.032, 0.02]} />
            <meshBasicMaterial color="#0f172a" />
          </mesh>
        </group>

        {/* College Backpack */}
        <group ref={backpackRef} position={[0, 1.12, -0.38]}>
          <mesh>
            <boxGeometry args={[0.62, 0.76, 0.32]} />
            <meshStandardMaterial color="#22d3ee" roughness={0.42} metalness={0.1} />
          </mesh>
          <mesh position={[0, -0.12, -0.18]}>
            <boxGeometry args={[0.44, 0.32, 0.12]} />
            <meshStandardMaterial color="#0f172a" roughness={0.6} />
          </mesh>
        </group>
      </group>

      {/* Office Bag */}
      <group ref={officeBagRef} position={[0.72, 0.42, 0.16]} visible={false}>
        <mesh>
          <boxGeometry args={[0.6, 0.42, 0.18]} />
          <meshStandardMaterial color="#0f172a" roughness={0.32} metalness={0.4} />
        </mesh>
        <mesh position={[0, 0.25, 0]}>
          <torusGeometry args={[0.11, 0.024, 8, 16, Math.PI]} />
          <meshStandardMaterial color="#22d3ee" emissive="#22d3ee" emissiveIntensity={0.45} />
        </mesh>
        <mesh position={[0, 0.02, 0.1]}>
          <boxGeometry args={[0.15, 0.06, 0.02]} />
          <meshStandardMaterial color="#fbbf24" metalness={0.75} roughness={0.2} />
        </mesh>
      </group>

      {/* Evolution Scan Ring */}
      <mesh ref={evoRingRef} rotation={[Math.PI / 2, 0, 0]} visible={false}>
        <torusGeometry args={[1.02, 0.055, 12, 48]} />
        <meshBasicMaterial color="#67e8f9" transparent opacity={0} />
      </mesh>

      {/* Laptop */}
      <group ref={laptopRef} position={[-1.58, 0.35, 0.55]} rotation={[0.12, 0.42, 0]} visible={false}>
        <mesh position={[0, 0.32, -0.22]}>
          <boxGeometry args={[0.98, 0.62, 0.04]} />
          <meshStandardMaterial color="#0f172a" emissive="#06b6d4" emissiveIntensity={0.32} />
        </mesh>
        <mesh position={[0, 0.32, -0.195]}>
          <planeGeometry args={[0.88, 0.52]} />
          <meshBasicMaterial color="#22d3ee" transparent opacity={0.85} />
        </mesh>
        <mesh position={[0, 0, 0.09]}>
          <boxGeometry args={[0.98, 0.04, 0.64]} />
          <meshStandardMaterial color="#334155" metalness={0.5} roughness={0.35} />
        </mesh>
      </group>

      {/* Floating Code Screens */}
      <group ref={screenLeftRef} position={[-2.05, 1.25, -0.3]} visible={false}>
        <mesh>
          <boxGeometry args={[1.1, 0.68, 0.03]} />
          <meshBasicMaterial color="#0e7490" transparent opacity={0.62} />
        </mesh>
        <mesh position={[-0.14, 0.14, 0.025]}>
          <planeGeometry args={[0.6, 0.05]} />
          <meshBasicMaterial color="#67e8f9" />
        </mesh>
        <mesh position={[-0.08, 0.02, 0.025]}>
          <planeGeometry args={[0.72, 0.05]} />
          <meshBasicMaterial color="#e0f2fe" />
        </mesh>
        <mesh position={[-0.2, -0.1, 0.025]}>
          <planeGeometry args={[0.45, 0.05]} />
          <meshBasicMaterial color="#fbbf24" />
        </mesh>
      </group>

      <group ref={screenRightRef} position={[2.0, 1.18, -0.38]} visible={false}>
        <mesh>
          <boxGeometry args={[1.02, 0.64, 0.03]} />
          <meshBasicMaterial color="#0891b2" transparent opacity={0.58} />
        </mesh>
        <mesh position={[0, 0.12, 0.025]}>
          <planeGeometry args={[0.64, 0.05]} />
          <meshBasicMaterial color="#67e8f9" />
        </mesh>
        <mesh position={[-0.08, -0.02, 0.025]}>
          <planeGeometry args={[0.5, 0.05]} />
          <meshBasicMaterial color="#ffffff" />
        </mesh>
      </group>

      {/* Achievement Trophy & Offer Letter */}
      <group ref={achievementRef} visible={false}>
        <group position={[1.72, 0.05, 0.42]}>
          <mesh position={[0, -0.25, 0]}>
            <boxGeometry args={[0.42, 0.2, 0.42]} />
            <meshStandardMaterial color="#0f172a" roughness={0.4} />
          </mesh>
          <mesh position={[0, 0.02, 0]}>
            <cylinderGeometry args={[0.08, 0.13, 0.38, 12]} />
            <meshStandardMaterial color="#fbbf24" metalness={0.85} roughness={0.2} />
          </mesh>
          <mesh position={[0, 0.36, 0]}>
            <cylinderGeometry args={[0.28, 0.15, 0.38, 16]} />
            <meshStandardMaterial color="#fbbf24" metalness={0.85} roughness={0.18} emissive="#fbbf24" emissiveIntensity={0.25} />
          </mesh>
        </group>

        <group position={[-1.58, 0.18, 0.5]} rotation={[0.06, 0.26, -0.08]}>
          <mesh>
            <boxGeometry args={[0.72, 0.92, 0.03]} />
            <meshStandardMaterial color="#f8fafc" roughness={0.4} />
          </mesh>
          <mesh position={[0, 0.24, 0.02]}>
            <planeGeometry args={[0.46, 0.08]} />
            <meshBasicMaterial color="#06b6d4" />
          </mesh>
          <mesh position={[0, 0.06, 0.02]}>
            <planeGeometry args={[0.5, 0.04]} />
            <meshBasicMaterial color="#94a3b8" />
          </mesh>
          <mesh position={[0, -0.05, 0.02]}>
            <planeGeometry args={[0.5, 0.04]} />
            <meshBasicMaterial color="#94a3b8" />
          </mesh>
          <mesh position={[0.15, -0.27, 0.025]}>
            <circleGeometry args={[0.095, 20]} />
            <meshBasicMaterial color="#fbbf24" />
          </mesh>
        </group>
      </group>

      {/* Morphing Cyan + White Dust Cloud */}
      <points ref={morphParticlesRef} visible={false}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[particleData.positions, 3]} />
          <bufferAttribute attach="attributes-color" args={[particleData.colors, 3]} />
        </bufferGeometry>
        <pointsMaterial
          size={isMobile ? 0.095 : 0.08}
          vertexColors
          transparent
          opacity={0.95}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </points>

      {/* Celebration Confetti */}
      <instancedMesh ref={confettiRef} args={[undefined, undefined, confettiCount]} visible={false}>
        <boxGeometry args={[1, 0.5, 0.14]} />
        <meshBasicMaterial color="#ffffff" />
      </instancedMesh>

      {/* Portal Zoom Rings */}
      <mesh ref={portalRingRef} position={[0, 0.15, 0.8]} visible={false}>
        <torusGeometry args={[1.42, 0.06, 12, 64]} />
        <meshBasicMaterial color="#22d3ee" transparent opacity={0} blending={THREE.AdditiveBlending} />
      </mesh>
      <mesh ref={portalInnerRef} position={[0, 0.15, 0.72]} visible={false}>
        <torusGeometry args={[1.34, 0.026, 10, 64]} />
        <meshBasicMaterial color="#67e8f9" transparent opacity={0} blending={THREE.AdditiveBlending} />
      </mesh>
    </>
  );
}

export function LaunchpadScene({ progressRef, isMobile, onWebGLContextLost }: LaunchpadSceneProps) {
  return (
    <Canvas
      dpr={isMobile ? [1, 1.4] : [1, 1.8]}
      camera={{ position: [0, 0.5, 5.8], fov: 44 }}
      gl={{ alpha: true, antialias: !isMobile, powerPreference: 'default' }}
      onCreated={({ gl }) => {
        const handleLost = (e: Event) => {
          e.preventDefault();
          console.error('[LAUNCHPAD 3D] Fallback triggered — webgl-context-lost');
          onWebGLContextLost?.();
        };
        gl.domElement.addEventListener('webglcontextlost', handleLost, false);
      }}
      style={{ background: 'transparent', width: '100%', height: '100%' }}
    >
      <SceneContent progressRef={progressRef} isMobile={isMobile} />
    </Canvas>
  );
}
