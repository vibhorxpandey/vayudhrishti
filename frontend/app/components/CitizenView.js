'use client';

import { useState, useRef } from 'react';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function CitizenView() {
  const [step, setStep] = useState('ready'); // ready | uploading | done
  const [classification, setClassification] = useState(null);
  const [messageHi, setMessageHi] = useState('');
  const [messageEn, setMessageEn] = useState('');
  const [preview, setPreview] = useState(null);
  const fileRef = useRef(null);

  const handleCapture = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setPreview(URL.createObjectURL(file));
    setStep('uploading');

    // Get GPS (or use default for demo)
    let lat = 25.440, lng = 83.065;
    try {
      const pos = await new Promise((resolve, reject) =>
        navigator.geolocation.getCurrentPosition(resolve, reject, { timeout: 3000 })
      );
      lat = pos.coords.latitude;
      lng = pos.coords.longitude;
    } catch { /* use default */ }

    const formData = new FormData();
    formData.append('file', file);
    formData.append('type', 'photo');
    formData.append('text', '');
    formData.append('lat', lat.toString());
    formData.append('lng', lng.toString());

    try {
      const res = await fetch(`${API}/report`, {
        method: 'POST',
        body: formData,
      });
      const data = await res.json();
      setClassification(data.classification);
      setMessageHi(data.message_hi);
      setMessageEn(data.message_en);
      setStep('done');
    } catch (err) {
      setMessageHi('सर्वर से कनेक्ट नहीं हो पा रहा');
      setMessageEn('Could not connect to server. Please try again.');
      setStep('done');
    }
  };

  const reset = () => {
    setStep('ready');
    setClassification(null);
    setPreview(null);
    setMessageHi('');
    setMessageEn('');
  };

  return (
    <div className="citizen-view">
      {/* Header */}
      <div className="citizen-header">
        <h1>वायुदृष्टि</h1>
        <p>Hyperlocal Pollution Reporting · Gangapur East</p>
      </div>

      {step === 'ready' && (
        <>
          {/* Big Report Button */}
          <button className="citizen-report-btn" onClick={() => fileRef.current?.click()}>
            <div className="camera-icon">📸</div>
            <div className="btn-hindi">धुआँ / धूल की रिपोर्ट करें</div>
            <div className="btn-english">Report Smoke / Dust</div>
          </button>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            capture="environment"
            onChange={handleCapture}
            style={{ display: 'none' }}
          />

          {/* WhatsApp note */}
          <div className="citizen-whatsapp-note">
            <span style={{ fontSize: '1.4rem' }}>💬</span>
            <div>
              <strong>WhatsApp पर भी भेज सकते हैं</strong><br />
              Also works on WhatsApp — send photo to +91-XXXX-XXXXXX
            </div>
          </div>

          {/* How it works */}
          <div style={{ padding: '0 24px' }}>
            <div className="card">
              <div className="card-header">कैसे काम करता है / How it works</div>
              <div className="card-body" style={{ fontSize: '0.85rem', lineHeight: 1.6 }}>
                <p><strong>1.</strong> 📸 फोटो खींचें — Take a photo of smoke or dust</p>
                <p><strong>2.</strong> 🤖 AI पहचान करेगा — AI identifies the pollution type</p>
                <p><strong>3.</strong> 🗺️ नक्शे पर दिखेगा — Appears on the city map</p>
                <p><strong>4.</strong> 🚨 अधिकारी को सूचना — Officials are alerted automatically</p>
              </div>
            </div>
          </div>
        </>
      )}

      {step === 'uploading' && (
        <div style={{ padding: 24, textAlign: 'center' }}>
          {preview && (
            <img
              src={preview}
              alt="Uploading"
              style={{ width: '100%', maxWidth: 320, borderRadius: 12, marginBottom: 16 }}
            />
          )}
          <div className="loading-spinner" style={{ width: 40, height: 40, borderWidth: 3 }} />
          <p style={{ marginTop: 12, fontFamily: 'var(--font-hindi)', fontSize: '1rem' }}>
            AI विश्लेषण कर रहा है...
          </p>
          <p style={{ color: 'var(--gray-500)', fontSize: '0.8rem' }}>
            Analyzing with Gemini AI...
          </p>
        </div>
      )}

      {step === 'done' && (
        <div style={{ padding: '8px 0' }}>
          {preview && (
            <div style={{ padding: '0 24px', marginBottom: 12 }}>
              <img
                src={preview}
                alt="Submitted"
                style={{ width: '100%', borderRadius: 12 }}
              />
            </div>
          )}

          {/* Confirmation */}
          <div className="citizen-confirmation">
            <div className="msg-hi">✅ {messageHi || 'आपकी रिपोर्ट दर्ज हो गई'}</div>
            <div className="msg-en">{messageEn || 'Your report has been registered'}</div>
          </div>

          {/* Classification card */}
          {classification && (
            <div className="citizen-classification">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                <strong style={{ fontSize: '0.95rem' }}>
                  {typeLabel(classification.source_type)}
                </strong>
                <span style={{
                  background: severityColor(classification.severity),
                  color: 'white',
                  padding: '2px 10px',
                  borderRadius: 4,
                  fontSize: '0.8rem',
                  fontWeight: 600,
                }}>
                  गंभीरता {classification.severity}/5
                </span>
              </div>

              {classification.visual_cues && (
                <div style={{ fontSize: '0.8rem', color: 'var(--gray-600)', marginBottom: 6 }}>
                  🔍 {classification.visual_cues.join(', ')}
                </div>
              )}

              {classification.reasoning && (
                <div style={{ fontSize: '0.78rem', color: 'var(--gray-500)', fontStyle: 'italic' }}>
                  {classification.reasoning}
                </div>
              )}

              {!classification.is_valid && (
                <div style={{
                  marginTop: 8, padding: '8px 12px', background: '#fff3e0',
                  borderRadius: 6, fontSize: '0.8rem', color: '#e65100',
                }}>
                  ⚠️ यह प्रदूषण नहीं लगता — This doesn't appear to be pollution
                </div>
              )}
            </div>
          )}

          {/* Report again */}
          <div style={{ padding: '0 24px', marginTop: 12 }}>
            <button
              onClick={reset}
              style={{
                width: '100%', padding: '14px', background: 'var(--navy)',
                color: 'white', border: 'none', borderRadius: 10,
                fontSize: '0.95rem', fontWeight: 600, cursor: 'pointer',
                fontFamily: 'var(--font-hindi)',
              }}
            >
              🔄 एक और रिपोर्ट करें / Report Another
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

function typeLabel(type) {
  const map = {
    garbage_burning: '🔥 कचरा जलाने का धुआँ',
    construction_dust: '🏗️ निर्माण की धूल',
    industrial_smoke: '🏭 औद्योगिक धुआँ',
    vehicular: '🚗 वाहन प्रदूषण',
    crop_residue: '🌾 पराली जलाना',
    fog_or_cloud: '🌫️ कोहरा / बादल',
    not_pollution: '❌ प्रदूषण नहीं',
  };
  return map[type] || type;
}

function severityColor(sev) {
  if (sev >= 5) return '#b71c1c';
  if (sev >= 4) return '#d32f2f';
  if (sev >= 3) return '#ff5722';
  if (sev >= 2) return '#ff9800';
  return '#4caf50';
}
