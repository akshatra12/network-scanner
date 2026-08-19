import { useRef, useState, useCallback } from 'react';
import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { OrbitControls, Text, Sphere } from '@react-three/drei';
import { motion, AnimatePresence } from 'framer-motion';
import { ZoomIn, ZoomOut, RefreshCw, X, Server, Router, Monitor, Globe, AlertTriangle } from 'lucide-react';
import * as THREE from 'three';
import { GlassCard } from '../components/ui/GlassCard';
import { mockNetworkNodes } from '../services/mockData';
import { cn } from '../utils/cn';

const NODE_COLORS = {
  router: '#f59e0b',
  server: '#06b6d4',
  workstation: '#8b5cf6',
  external: '#6b7280',
  suspicious: '#ef4444',
};

const NODE_ICONS = { router: Router, server: Server, workstation: Monitor, external: Globe, suspicious: AlertTriangle };

const EDGES = [
  ['router-01', 'server-01'],
  ['router-01', 'server-02'],
  ['router-01', 'workstation-01'],
  ['router-01', 'workstation-02'],
  ['router-01', 'external-01'],
  ['external-01', 'suspicious-01'],
  ['server-01', 'server-02'],
];

function NetworkNode3D({ node, onClick, isSelected }) {
  const ref = useRef();
  const color = NODE_COLORS[node.type] || '#06b6d4';

  useFrame((state) => {
    if (ref.current) {
      ref.current.position.y = node.y + Math.sin(state.clock.elapsedTime * 0.8 + node.id.charCodeAt(0)) * 0.1;
    }
  });

  return (
    <group ref={ref} position={[node.x, node.y, node.z]} onClick={() => onClick(node)}>
      <Sphere args={[0.2, 16, 16]}>
        <meshStandardMaterial
          color={color}
          emissive={color}
          emissiveIntensity={isSelected ? 1.5 : 0.5}
          roughness={0.3}
          metalness={0.5}
        />
      </Sphere>
      {/* Outer ring for selected */}
      {isSelected && (
        <mesh>
          <ringGeometry args={[0.28, 0.35, 32]} />
          <meshBasicMaterial color={color} transparent opacity={0.6} side={THREE.DoubleSide} />
        </mesh>
      )}
      {/* Risk indicator */}
      {(node.risk === 'critical' || node.risk === 'high') && (
        <mesh position={[0.15, 0.15, 0]}>
          <sphereGeometry args={[0.06, 8, 8]} />
          <meshBasicMaterial color="#ef4444" />
        </mesh>
      )}
    </group>
  );
}

function NetworkEdge({ from, to }) {
  const fromNode = mockNetworkNodes.find(n => n.id === from);
  const toNode = mockNetworkNodes.find(n => n.id === to);
  if (!fromNode || !toNode) return null;

  const points = [
    new THREE.Vector3(fromNode.x, fromNode.y, fromNode.z),
    new THREE.Vector3(toNode.x, toNode.y, toNode.z),
  ];
  const geometry = new THREE.BufferGeometry().setFromPoints(points);

  return (
    <line geometry={geometry}>
      <lineBasicMaterial color="#06b6d4" transparent opacity={0.2} />
    </line>
  );
}

function NetworkScene({ onNodeClick, selectedNode }) {
  return (
    <>
      <ambientLight intensity={0.4} />
      <pointLight position={[5, 5, 5]} color="#06b6d4" intensity={0.8} />
      <pointLight position={[-5, -5, -5]} color="#8b5cf6" intensity={0.5} />

      {EDGES.map(([from, to]) => (
        <NetworkEdge key={`${from}-${to}`} from={from} to={to} />
      ))}

      {mockNetworkNodes.map(node => (
        <NetworkNode3D
          key={node.id}
          node={node}
          onClick={onNodeClick}
          isSelected={selectedNode?.id === node.id}
        />
      ))}

      <OrbitControls enablePan={true} minDistance={3} maxDistance={15} />
    </>
  );
}

function NodePanel({ node, onClose }) {
  if (!node) return null;
  const Icon = NODE_ICONS[node.type] || Server;

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0, x: 20 }}
        animate={{ opacity: 1, x: 0 }}
        exit={{ opacity: 0, x: 20 }}
        className="absolute top-4 right-4 w-72 glass-strong rounded-2xl p-5 border border-white/10 z-10"
      >
        <div className="flex items-start justify-between mb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center"
              style={{ background: `${NODE_COLORS[node.type]}20`, border: `1px solid ${NODE_COLORS[node.type]}40` }}>
              <Icon size={18} style={{ color: NODE_COLORS[node.type] }} />
            </div>
            <div>
              <p className="font-mono font-bold text-white">{node.label}</p>
              <p className="text-xs text-gray-500 capitalize">{node.type}</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 rounded-lg text-gray-500 hover:text-white hover:bg-white/10 transition-all">
            <X size={14} />
          </button>
        </div>

        <div className="space-y-3 text-sm">
          <div className="flex justify-between">
            <span className="text-gray-500">IP Address</span>
            <span className="font-mono text-white">{node.ip}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">OS</span>
            <span className="text-white">{node.os}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-gray-500">Open Ports</span>
            <div className="flex gap-1 flex-wrap justify-end">
              {node.ports.map(p => (
                <span key={p} className="px-1.5 py-0.5 rounded font-mono text-xs bg-white/10 text-gray-300">{p}</span>
              ))}
            </div>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-gray-500">Risk Level</span>
            <span className={cn('text-xs font-bold uppercase px-2 py-1 rounded-lg', {
              critical: 'bg-red-500/20 text-red-400',
              high: 'bg-orange-500/20 text-orange-400',
              medium: 'bg-yellow-500/20 text-yellow-400',
              low: 'bg-green-500/20 text-green-400',
            }[node.risk])}>
              {node.risk}
            </span>
          </div>
        </div>
      </motion.div>
    </AnimatePresence>
  );
}

export default function NetworkMap() {
  const [selectedNode, setSelectedNode] = useState(null);
  const controlsRef = useRef();

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white mb-1">Network Topology</h2>
          <p className="text-gray-500 text-sm">Interactive 3D visualization of your network infrastructure</p>
        </div>
        <div className="flex gap-2">
          {Object.entries(NODE_COLORS).map(([type, color]) => (
            <div key={type} className="flex items-center gap-1.5">
              <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: color }} />
              <span className="text-xs text-gray-500 capitalize">{type}</span>
            </div>
          ))}
        </div>
      </div>

      <GlassCard className="overflow-hidden relative" style={{ height: '65vh' }}>
        <Canvas camera={{ position: [0, 3, 10], fov: 55 }} gl={{ antialias: true, alpha: true }}>
          <fog attach="fog" args={['#020617', 15, 30]} />
          <NetworkScene onNodeClick={setSelectedNode} selectedNode={selectedNode} />
        </Canvas>

        <NodePanel node={selectedNode} onClose={() => setSelectedNode(null)} />

        {/* Controls hint */}
        <div className="absolute bottom-4 left-4 text-xs text-gray-600 space-y-1">
          <div>🖱 Drag to rotate · Scroll to zoom · Click nodes</div>
        </div>
      </GlassCard>

      {/* Legend / Node list */}
      <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
        {mockNetworkNodes.map(node => {
          const Icon = NODE_ICONS[node.type] || Server;
          return (
            <motion.button
              key={node.id}
              whileHover={{ y: -2 }}
              onClick={() => setSelectedNode(node)}
              className={cn(
                'glass rounded-xl p-3 text-left transition-all border',
                selectedNode?.id === node.id ? 'border-cyber-cyan/50 bg-cyber-cyan/5' : 'border-white/8 hover:border-white/15'
              )}
            >
              <Icon size={14} style={{ color: NODE_COLORS[node.type] }} className="mb-2" />
              <p className="text-xs font-mono text-white truncate">{node.label}</p>
              <p className="text-xs text-gray-500 truncate">{node.ip}</p>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
}
