'use client';

import { useState, useRef, useMemo, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Environment } from '@react-three/drei';
import * as THREE from 'three';

// Fallback Approach: Auto-orbit 3D scene with HTML scroll overlay.
function CityGrid() {
  const [wards, setWards] = useState([]);

  useEffect(() => {
    fetch('/data/wards.json')
      .then(r => r.json())
      .then(data => setWards(data))
      .catch(e => console.error(e));
  }, []);

  const geometries = useMemo(() => {
    if (!wards.length) return [];
    
    // Calculate a rough center to offset the polygons around 0,0,0
    const centerLat = 25.45;
    const centerLng = 83.05;
    const scale = 500; // scale factor to make it visible in 3D space

    return wards.map(ward => {
      const shape = new THREE.Shape();
      ward.polygon.forEach((pt, i) => {
        // pts are [lat, lng]. Map to [x, z]
        const x = (pt[1] - centerLng) * scale;
        const z = -(pt[0] - centerLat) * scale;
        if (i === 0) shape.moveTo(x, z);
        else shape.lineTo(x, z);
      });
      
      const extrudeSettings = { depth: 0.5 + Math.random(), bevelEnabled: false };
      const geom = new THREE.ExtrudeGeometry(shape, extrudeSettings);
      geom.rotateX(Math.PI / 2); // Lay flat on XZ plane
      
      return { geom, id: ward.id, role: ward.role };
    });
  }, [wards]);

  return (
    <group>
      {geometries.map((g, i) => (
        <mesh key={g.id} geometry={g.geom}>
          <meshStandardMaterial 
            color={g.role.includes('hotspot') ? '#331111' : '#111827'} 
            roughness={0.8}
            wireframe={false}
          />
          <lineSegments>
            <edgesGeometry args={[g.geom]} />
            <lineBasicMaterial color="#1F2A3D" />
          </lineSegments>
        </mesh>
      ))}
    </group>
  );
}

function Plumes() {
  const particlesCount = 2000;
  const positions = useMemo(() => {
    const pos = new Float32Array(particlesCount * 3);
    for(let i=0; i<particlesCount; i++) {
      // rough positions near hotspots
      pos[i*3] = (Math.random() - 0.5) * 5;
      pos[i*3+1] = Math.random() * 10;
      pos[i*3+2] = (Math.random() - 0.5) * 5;
    }
    return pos;
  }, []);

  const pointsRef = useRef();

  useFrame((state) => {
    if (pointsRef.current) {
      pointsRef.current.rotation.y = state.clock.getElapsedTime() * 0.1;
      pointsRef.current.position.y = Math.sin(state.clock.getElapsedTime() * 0.5) * 0.5;
    }
  });

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={particlesCount} array={positions} itemSize={3} />
      </bufferGeometry>
      <pointsMaterial size={0.1} color="#EF4444" transparent opacity={0.6} depthWrite={false} blending={THREE.AdditiveBlending} />
    </points>
  );
}

export default function Landing() {
  const router = useRouter();

  return (
    <div style={{ width: '100%', height: '100vh', position: 'relative', background: 'var(--bg-main)', overflow: 'hidden' }}>
      
      {/* 3D Background */}
      <div style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', zIndex: 0 }}>
        <Canvas camera={{ position: [0, 15, 20], fov: 45 }} dpr={[1, 1.5]}>
          <ambientLight intensity={0.2} />
          <directionalLight position={[10, 20, 10]} intensity={1.5} color="#F59E0B" />
          <CityGrid />
          <Plumes />
          <OrbitControls autoRotate autoRotateSpeed={0.5} enableZoom={false} enablePan={false} maxPolarAngle={Math.PI / 2.2} />
          <Environment preset="city" />
        </Canvas>
      </div>

      {/* HTML Overlay (Scroll Story Fallback) */}
      <div style={{ position: 'relative', zIndex: 10, width: '100%', height: '100%', overflowY: 'auto', scrollSnapType: 'y mandatory' }}>
        
        {/* Beat 1 */}
        <section style={{ height: '100vh', scrollSnapAlign: 'start', display: 'flex', flexDirection: 'column', justifyContent: 'center', padding: '10%' }}>
          <h1 style={{ fontSize: '4rem', fontWeight: 700, letterSpacing: '-0.02em', maxWidth: 800 }}>
            VayuDrishti
          </h1>
          <div className="card p-4" style={{ width: 'fit-content', marginTop: 24, background: 'rgba(17, 24, 39, 0.8)', backdropFilter: 'blur(8px)' }}>
            <div className="mono" style={{ color: 'var(--text-muted)' }}>City Average:</div>
            <div className="mono" style={{ fontSize: '2rem', color: 'var(--c-moderate)' }}>92 · MODERATE</div>
          </div>
        </section>

        {/* Beat 2 */}
        <section style={{ height: '100vh', scrollSnapAlign: 'start', display: 'flex', flexDirection: 'column', justifyContent: 'center', padding: '10%', alignItems: 'flex-end' }}>
          <div className="card p-4" style={{ width: 'fit-content', background: 'rgba(17, 24, 39, 0.8)', backdropFilter: 'blur(8px)', border: '1px solid var(--c-severe)' }}>
            <div className="mono" style={{ color: 'var(--text-muted)' }}>Street Level (Hotspot A):</div>
            <div className="mono" style={{ fontSize: '3rem', color: 'var(--c-severe)' }}>380 · SEVERE</div>
            <div style={{ color: 'var(--text-muted)', marginTop: 8 }}>The reality missed by city averages.</div>
          </div>
        </section>

        {/* Beat 3 & 4 */}
        <section style={{ height: '100vh', scrollSnapAlign: 'start', display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center', background: 'linear-gradient(to top, var(--bg-main) 0%, transparent 100%)' }}>
          <h2 style={{ fontSize: '2.5rem', marginBottom: 48 }}>Multi-Signal Fusion.</h2>
          <div className="flex-row gap-6">
            <button 
              onClick={() => router.push('/report')}
              className="card"
              style={{ padding: '16px 32px', background: 'var(--c-accent)', color: '#000', borderRadius: 8, fontSize: '1.1rem', fontWeight: 600, border: 'none' }}
            >
              Report Pollution
            </button>
            <button 
              onClick={() => router.push('/command')}
              className="card"
              style={{ padding: '16px 32px', background: 'var(--bg-surface)', border: '1px solid var(--line-color)', color: '#fff', borderRadius: 8, fontSize: '1.1rem', fontWeight: 600 }}
            >
              Open Command Center
            </button>
          </div>
        </section>

      </div>
    </div>
  );
}
