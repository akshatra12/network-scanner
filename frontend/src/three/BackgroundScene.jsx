import { useRef, useMemo } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Points, PointMaterial, Line } from '@react-three/drei';
import * as THREE from 'three';

function ParticleField({ count = 800 }) {
  const ref = useRef();
  const positions = useMemo(() => {
    const pos = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      pos[i * 3] = (Math.random() - 0.5) * 30;
      pos[i * 3 + 1] = (Math.random() - 0.5) * 20;
      pos[i * 3 + 2] = (Math.random() - 0.5) * 20;
    }
    return pos;
  }, [count]);

  useFrame((state) => {
    if (ref.current) {
      ref.current.rotation.y = state.clock.elapsedTime * 0.02;
      ref.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.01) * 0.05;
    }
  });

  return (
    <Points ref={ref} positions={positions} stride={3} frustumCulled={false}>
      <PointMaterial
        transparent color="#06b6d4" size={0.04} sizeAttenuation={true} depthWrite={false} opacity={0.6}
      />
    </Points>
  );
}

function FloatingNodes({ count = 20 }) {
  const nodes = useMemo(() => Array.from({ length: count }, (_, i) => ({
    position: [
      (Math.random() - 0.5) * 20,
      (Math.random() - 0.5) * 12,
      (Math.random() - 0.5) * 10,
    ],
    scale: Math.random() * 0.08 + 0.04,
    speed: Math.random() * 0.5 + 0.2,
    phase: Math.random() * Math.PI * 2,
    color: Math.random() > 0.5 ? '#06b6d4' : '#8b5cf6',
  })), [count]);

  const refs = useRef(nodes.map(() => null));

  useFrame((state) => {
    refs.current.forEach((ref, i) => {
      if (ref) {
        const node = nodes[i];
        ref.position.y = nodes[i].position[1] + Math.sin(state.clock.elapsedTime * node.speed + node.phase) * 0.3;
        ref.rotation.y = state.clock.elapsedTime * 0.3;
      }
    });
  });

  return (
    <>
      {nodes.map((node, i) => (
        <mesh
          key={i}
          ref={el => refs.current[i] = el}
          position={node.position}
        >
          <octahedronGeometry args={[node.scale, 0]} />
          <meshBasicMaterial color={node.color} transparent opacity={0.5} wireframe />
        </mesh>
      ))}
    </>
  );
}

function ConnectionLines({ count = 15 }) {
  const lines = useMemo(() => Array.from({ length: count }, () => {
    const start = [(Math.random() - 0.5) * 20, (Math.random() - 0.5) * 12, (Math.random() - 0.5) * 10];
    const end = [(Math.random() - 0.5) * 20, (Math.random() - 0.5) * 12, (Math.random() - 0.5) * 10];
    return { start, end, color: Math.random() > 0.5 ? '#06b6d4' : '#8b5cf6' };
  }), [count]);

  return (
    <>
      {lines.map((line, i) => (
        <Line
          key={i}
          points={[line.start, line.end]}
          color={line.color}
          lineWidth={0.3}
          transparent
          opacity={0.15}
        />
      ))}
    </>
  );
}

function WireframeGlobe() {
  const ref = useRef();
  useFrame((state) => {
    if (ref.current) {
      ref.current.rotation.y = state.clock.elapsedTime * 0.05;
      ref.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.03) * 0.1;
    }
  });

  return (
    <mesh ref={ref} position={[6, 0, -5]}>
      <sphereGeometry args={[3, 16, 16]} />
      <meshBasicMaterial color="#06b6d4" wireframe transparent opacity={0.08} />
    </mesh>
  );
}

function MouseParallax() {
  const { camera } = useThree();
  const mouse = useRef({ x: 0, y: 0 });

  useFrame(() => {
    camera.position.x += (mouse.current.x * 0.5 - camera.position.x) * 0.02;
    camera.position.y += (mouse.current.y * 0.5 - camera.position.y) * 0.02;
    camera.lookAt(0, 0, 0);
  });

  return null;
}

export default function BackgroundScene() {
  const handleMouseMove = (e) => {
    // Passed via event but we use a ref approach in child
  };

  return (
    <div className="fixed inset-0 pointer-events-none" style={{ zIndex: 0 }}>
      <Canvas
        camera={{ position: [0, 0, 12], fov: 60 }}
        gl={{ antialias: false, alpha: true }}
        style={{ background: 'transparent' }}
      >
        <fog attach="fog" args={['#020617', 20, 40]} />
        <ParticleField count={600} />
        <FloatingNodes count={15} />
        <ConnectionLines count={20} />
        <WireframeGlobe />
        <MouseParallax />
      </Canvas>
    </div>
  );
}
