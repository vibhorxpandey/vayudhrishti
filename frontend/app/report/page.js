'use client';

import { useState } from 'react';
import { Camera, MapPin, CheckCircle, Mic, Globe } from 'lucide-react';
import { motion, useMotionValue, useTransform } from 'framer-motion';

export default function CitizenReport() {
  const [step, setStep] = useState(1); // 1: Photo, 2: Location, 3: Done
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [lang, setLang] = useState('en'); // 'en' or 'hi'

  const t = {
    en: { photo: "Take a Photo", location: "Confirm Location", analyzing: "Analyzing...", step1: "Photo", step2: "Location", step3: "Done", voice: "Record Voice Note" },
    hi: { photo: "फोटो लें", location: "स्थान की पुष्टि करें", analyzing: "विश्लेषण हो रहा है...", step1: "फोटो", step2: "स्थान", step3: "हो गया", voice: "आवाज़ रिकॉर्ड करें" }
  };

  // Simulated upload flow
  const handlePhotoSubmit = () => {
    setStep(2);
  };

  const handleLocationSubmit = () => {
    setLoading(true);
    // Simulate backend response
    setTimeout(() => {
      setResult({
        pollution_type: 'garbage_burning',
        severity: 4,
        hindi_label: 'कचरा जलाना',
        english_label: 'Garbage Burning'
      });
      setStep(3);
      setLoading(false);
    }, 1500);
  };

  return (
    <div className="theme-light" style={{ minHeight: '100vh', padding: 24, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
      
      {/* Language Toggle */}
      <div style={{ position: 'absolute', top: 16, right: 16, display: 'flex', gap: 8 }}>
        <button 
          onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}
          style={{ background: 'var(--bg-surface)', border: '1px solid var(--line-color)', padding: '6px 12px', borderRadius: 16, display: 'flex', alignItems: 'center', gap: 6, fontWeight: 600, color: 'var(--text-main)' }}
        >
          <Globe size={16} /> {lang === 'en' ? 'हिन्दी' : 'English'}
        </button>
      </div>

      {/* 3-Step Progress */}
      <div className="flex-row items-center justify-between" style={{ width: '100%', maxWidth: 400, marginTop: 48, marginBottom: 64 }}>
        <StepIndicator active={step >= 1} label={t[lang].step1} />
        <div style={{ flex: 1, height: 2, background: step >= 2 ? 'var(--c-accent)' : 'var(--line-color)', margin: '0 8px' }} />
        <StepIndicator active={step >= 2} label={t[lang].step2} />
        <div style={{ flex: 1, height: 2, background: step >= 3 ? 'var(--c-accent)' : 'var(--line-color)', margin: '0 8px' }} />
        <StepIndicator active={step >= 3} label={t[lang].step3} />
      </div>

      {step === 1 && (
        <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="flex-col items-center gap-10">
          
          {/* Photo Button */}
          <div className="flex-col items-center gap-4">
            <button 
              onClick={handlePhotoSubmit}
              style={{ 
                width: 120, height: 120, borderRadius: 60, 
                background: 'var(--c-accent)', 
                boxShadow: 'var(--shadow-main)',
                display: 'flex', alignItems: 'center', justifyContent: 'center'
              }}
            >
              <Camera size={48} color="#000" />
            </button>
            <div style={{ fontSize: '1.2rem', fontWeight: 500, color: 'var(--text-main)' }}>{t[lang].photo}</div>
          </div>

          <div style={{ width: '100%', height: 1, background: 'var(--line-color)' }} />

          {/* Voice Input Button (Inclusivity Feature) */}
          <div className="flex-col items-center gap-4 opacity-80">
            <button 
              onClick={handlePhotoSubmit}
              style={{ 
                width: 80, height: 80, borderRadius: 40, 
                background: 'var(--bg-surface)', border: '2px solid var(--line-color)',
                display: 'flex', alignItems: 'center', justifyContent: 'center'
              }}
            >
              <Mic size={32} color="var(--text-main)" />
            </button>
            <div style={{ fontSize: '1rem', fontWeight: 500, color: 'var(--text-muted)' }}>{t[lang].voice}</div>
          </div>
        </motion.div>
      )}

      {step === 2 && (
        <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="flex-col items-center gap-6" style={{ width: '100%', maxWidth: 400 }}>
          <div className="card" style={{ width: '100%', height: 200, display: 'flex', alignItems: 'center', justifyContent: 'center', background: 'var(--line-color)' }}>
            <MapPin size={32} color="var(--text-muted)" />
          </div>
          <button 
            onClick={handleLocationSubmit}
            disabled={loading}
            className="card"
            style={{ width: '100%', padding: '16px', background: 'var(--text-main)', color: '#fff', fontSize: '1.1rem', fontWeight: 600, border: 'none' }}
          >
            {loading ? t[lang].analyzing : t[lang].location}
          </button>
        </motion.div>
      )}

      {step === 3 && result && (
        <TiltCard result={result} />
      )}
    </div>
  );
}

function StepIndicator({ active, label }) {
  return (
    <div className="flex-col items-center gap-2">
      <div style={{ 
        width: 32, height: 32, borderRadius: 16, 
        background: active ? 'var(--c-accent)' : 'var(--bg-surface)', 
        border: active ? 'none' : '2px solid var(--line-color)',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        color: active ? '#000' : 'var(--text-muted)'
      }}>
        {active && <CheckCircle size={18} />}
      </div>
      <span style={{ fontWeight: 600, color: active ? 'var(--text-main)' : 'var(--text-muted)' }}>{label}</span>
    </div>
  );
}

function TiltCard({ result }) {
  const x = useMotionValue(200);
  const y = useMotionValue(200);

  const rotateX = useTransform(y, [0, 400], [6, -6]);
  const rotateY = useTransform(x, [0, 400], [-6, 6]);

  function handleMouse(event) {
    const rect = event.currentTarget.getBoundingClientRect();
    x.set(event.clientX - rect.left);
    y.set(event.clientY - rect.top);
  }

  return (
    <motion.div
      onMouseMove={handleMouse}
      onMouseLeave={() => { x.set(200); y.set(200); }}
      style={{ rotateX, rotateY, perspective: 1000 }}
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="card p-6 flex-col gap-4"
    >
      <div className="flex-row justify-center"><CheckCircle size={48} color="var(--c-good)" /></div>
      <div style={{ textAlign: 'center', fontSize: '1.5rem', fontWeight: 700 }}>{result.hindi_label}</div>
      <div style={{ textAlign: 'center', fontSize: '1rem', color: 'var(--text-muted)' }}>{result.english_label}</div>
      
      <div className="flex-row items-center justify-center gap-2" style={{ marginTop: 16 }}>
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} style={{ width: 12, height: 12, borderRadius: 6, background: i < result.severity ? 'var(--c-severe)' : 'var(--line-color)' }} />
        ))}
      </div>
      <div style={{ textAlign: 'center', fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: 8 }}>
        Severity: {result.severity}/5
      </div>
    </motion.div>
  );
}
