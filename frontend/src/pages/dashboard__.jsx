import { useLocation, useNavigate } from 'react-router-dom'
import { useState, useEffect } from 'react'

function Dashboard__() {
  const location = useLocation()
  const navigate = useNavigate()
  const focusCam = location.state?.focusCam || null
  const [modalCam, setModalCam] = useState(null)
  const [zoom, setZoom] = useState(1)

  // 실제 백엔드 YAML 설정(Office_Cam, Hallway_Cam)에 맞춘 카메라 리스트
  const cams = [
    { id: 'Office_Cam', name: 'Office Cam — Main Office', status: 'Normal', statusColor: '#22c55e', msg: 'No alerts' },
    { id: 'Hallway_Cam', name: 'Hallway Cam — Corridor', status: 'Suspected', statusColor: '#f59e0b', msg: 'Object detected' },
  ]

  useEffect(() => {
    if (focusCam) {
      const cam = cams.find(c => c.id === focusCam)
      if (cam) setModalCam(cam)
      navigate('/dashboard', { replace: true, state: {} })
    }
  }, [])

  const handleOpenModal = (cam) => {
    setModalCam(cam)
    setZoom(1)
  }

  return (
    <div style={{ padding: '16px', display: 'flex', flexDirection: 'column', gap: '12px', height: '100%', overflow: 'auto' }}>

      {/* Stat Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
        {[
          { label: 'Active Streams', value: cams.length.toString(), color: '#3b82f6' },
          { label: 'System Status', value: 'Online', color: '#22c55e' },
        ].map((card, i) => (
          <div key={i} style={{ background: 'white', borderRadius: '10px', padding: '16px 20px', border: '1px solid #e5e7eb' }}>
            <div style={{ fontSize: '12px', color: '#6b7280', marginBottom: '6px' }}>{card.label}</div>
            <div style={{ fontSize: '28px', fontWeight: '700', color: card.color }}>{card.value}</div>
          </div>
        ))}
      </div>

      {/* Multi-CCTV Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', flex: 1 }}>
        {cams.map((cam) => (
          <div key={cam.id}
            onClick={() => handleOpenModal(cam)}
            style={{
              background: '#111827',
              borderRadius: '10px',
              padding: '12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '8px',
              border: cam.status === 'Confirmed' ? '1px solid #ef4444' : '1px solid transparent',
              cursor: 'pointer',
            }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ color: '#9ca3af', fontSize: '12px' }}>{cam.name}</span>
              <span style={{ background: '#22c55e', color: 'white', fontSize: '10px', padding: '2px 6px', borderRadius: '8px' }}>● LIVE</span>
            </div>
            {/* 동적 스트리밍 경로 적용 */}
            <div style={{ flex: 1, background: '#1f2937', borderRadius: '6px', minHeight: '180px', display: 'flex', alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}>
              <img 
                src={`http://localhost:5000/video_feed/${cam.id}`} 
                alt={`${cam.id} stream`} 
                style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                onError={(e) => { e.target.style.display='none'; e.target.nextSibling.style.display='block'; }}
              />
              <span style={{ color: '#4b5563', fontSize: '12px', display: 'none' }}>Waiting for stream...</span>
            </div>
            <div style={{ fontSize: '11px', color: cam.statusColor }}>{cam.status} — {cam.msg}</div>
          </div>
        ))}
      </div>

      {/* Right Panel (Alerts & Timeline) */}
      <div style={{ position: 'fixed', right: 0, top: '48px', width: '260px', background: 'white', borderLeft: '1px solid #e5e7eb', padding: '16px', display: 'flex', flexDirection: 'column', gap: '16px', height: 'calc(100vh - 48px)', overflow: 'auto' }}>
        <div>
          <div style={{ fontSize: '11px', fontWeight: '600', color: '#6b7280', marginBottom: '10px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Real-time Alerts</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            <div style={{ border: `1px solid #e5e7eb`, borderLeft: `3px solid #f59e0b`, borderRadius: '0 8px 8px 0', padding: '10px', background: '#fffbeb' }}>
              <div style={{ fontWeight: '600', fontSize: '13px' }}>Monitoring Started</div>
              <div style={{ fontSize: '11px', color: '#6b7280', marginTop: '2px' }}>System Initialized</div>
            </div>
          </div>
        </div>
      </div>

      {/* 카메라 모달 (확대 보기) */}
      {modalCam && (
        <div onClick={() => setModalCam(null)} style={{
          position: 'fixed', top: 0, left: 0, width: '100vw', height: '100vh',
          background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000,
        }}>
          <div onClick={e => e.stopPropagation()} style={{
            background: '#111827', borderRadius: '12px', padding: '20px', width: '800px',
          }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <span style={{ color: 'white', fontWeight: '600', fontSize: '15px' }}>{modalCam.name}</span>
                <span style={{ background: '#22c55e', color: 'white', fontSize: '10px', padding: '2px 6px', borderRadius: '8px' }}>● LIVE</span>
              </div>
              <button onClick={() => setModalCam(null)} style={{ background: 'none', border: 'none', color: '#9ca3af', fontSize: '20px', cursor: 'pointer' }}>✕</button>
            </div>

            <div style={{ background: '#1f2937', borderRadius: '8px', height: '450px', overflow: 'hidden', marginBottom: '12px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <div style={{ transform: `scale(${zoom})`, transition: 'transform 0.2s', width: '100%', height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <img 
                  src={`http://localhost:5000/video_feed/${modalCam.id}`} 
                  alt="Full Stream" 
                  style={{ width: '100%', height: '100%', objectFit: 'contain' }} 
                />
              </div>
            </div>

            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ fontSize: '12px', color: modalCam.statusColor }}>{modalCam.status} — {modalCam.msg}</div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <button onClick={() => setZoom(z => Math.max(1, z - 0.25))} style={{ background: '#374151', color: 'white', border: 'none', borderRadius: '6px', width: '32px', height: '32px', cursor: 'pointer' }}>−</button>
                <button onClick={() => setZoom(z => Math.min(3, z + 0.25))} style={{ background: '#374151', color: 'white', border: 'none', borderRadius: '6px', width: '32px', height: '32px', cursor: 'pointer' }}>+</button>
                <button onClick={() => setZoom(1)} style={{ background: '#374151', color: '#9ca3af', border: 'none', borderRadius: '6px', padding: '0 10px', height: '32px', fontSize: '12px', cursor: 'pointer' }}>Reset</button>
              </div>
            </div>
          </div>
        </div>
      )}

    </div>
  )
}

export default Dashboard__