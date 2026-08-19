import { useRef, useMemo } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Sphere, Line } from '@react-three/drei';
import * as THREE from 'three';
import { mockThreatEvents } from '../../services/mockData';

function Globe() {
  const ref = useRef();
  useFrame((state) => {
    if (ref.current) ref.current.rotation.y = state.clock.elapsedTime * 0.1;
  });

  return (
    <group ref={ref}>
      {/* Main globe */}
      <Sphere args={[2, 48, 48]}>
        <meshStandardMaterial color="#0a0f1e" transparent opacity={0.9} roughness={0.8} metalness={0.2} />
      </Sphere>
      {/* Grid overlay */}
      <Sphere args={[2.01, 24, 24]}>
        <meshBasicMaterial color="#06b6d4" wireframe transparent opacity={0.08} />
      </Sphere>
      {/* Outer glow */}
      <Sphere args={[2.1, 32, 32]}>
        <meshBasicMaterial color="#06b6d4" transparent opacity={0.03} side={THREE.BackSide} />
      </Sphere>
    </group>
  );
}

function latLngToXYZ(lat, lng, radius = 2.1) {
  const phi = (90 - lat) * (Math.PI / 180);
  const theta = (lng + 180) * (Math.PI / 180);
  return [
    -radius * Math.sin(phi) * Math.cos(theta),
    radius * Math.cos(phi),
    radius * Math.sin(phi) * Math.sin(theta),
  ];
}

function ThreatNode({ event }) {
  const ref = useRef();
  const pos = latLngToXYZ(event.lat, event.lng);
  const color = event.severity === 'critical' ? '#ef4444' : event.severity === 'high' ? '#f97316' : '#f59e0b';

  useFrame((state) => {
    if (ref.current) {
      ref.current.scale.setScalar(1 + Math.sin(state.clock.elapsedTime * 2) * 0.2);
    }
  });

  return (
    <group position={pos}>
      <mesh ref={ref}>
        <sphereGeometry args={[0.04, 8, 8]} />
        <meshBasicMaterial color={color} />
      </mesh>
      {/* Pulse ring */}
      <mesh>
        <ringGeometry args={[0.06, 0.1, 16]} />
        <meshBasicMaterial color={color} transparent opacity={0.4} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
}

function AttackPaths() {
  const paths = useMemo(() => {
    const connections = [];
    for (let i = 0; i < mockThreatEvents.length - 1; i++) {
      const a = latLngToXYZ(mockThreatEvents[i].lat, mockThreatEvents[i].lng);
      const b = latLngToXYZ(mockThreatEvents[i + 1].lat, mockThreatEvents[i + 1].lng);
      // Midpoint elevated for arc
      const mid = [(a[0] + b[0]) / 2 * 1.4, (a[1] + b[1]) / 2 * 1.4, (a[2] + b[2]) / 2 * 1.4];
      connections.push({ points: [a, mid, b], color: '#ef4444' });
    }
    return connections;
  }, []);

  return (
    <>
      {paths.map((path, i) => (
        <Line key={i} points={path.points} color={path.color} lineWidth={0.5} transparent opacity={0.3} />
      ))}
    </>
  );
}

export default function ThreatGlobe({ height = 400 }) {
  return (
    <div style={{ height }} className="w-full">
      <Canvas camera={{ position: [0, 0, 5], fov: 50 }} gl={{ antialias: true, alpha: true }}>
        <ambientLight intensity={0.3} />
        <pointLight position={[5, 5, 5]} intensity={0.5} color="#06b6d4" />
        <pointLight position={[-5, -5, -5]} intensity={0.3} color="#8b5cf6" />
        <Globe />
        {mockThreatEvents.map((event, i) => (
          <ThreatNode key={i} event={event} />
        ))}
        <AttackPaths />
        <OrbitControls enableZoom={true} enablePan={false} autoRotate autoRotateSpeed={0.5} minDistance={3} maxDistance={8} />
      </Canvas>
    </div>
  );
}
