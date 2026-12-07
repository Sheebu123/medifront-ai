'use client'

import { useCallback, useEffect, useRef, useState, type ChangeEvent } from 'react'
import {
  AlertTriangle,
  Camera,
  CameraOff,
  LoaderCircle,
  ShieldCheck,
  Upload,
  Users,
  Video,
} from 'lucide-react'

import {
  FastApiError,
  detectVisionImage,
  getVisionFrame,
  getVisionStatus,
  startVisionCamera,
  stopVisionCamera,
  type VisionDetection,
} from '@/lib/api/fastapi'

function getErrorMessage(error: unknown): string {
  if (error instanceof FastApiError) return error.message
  if (error instanceof Error) return error.message
  return 'Unable to communicate with the Vision Monitor service.'
}

export default function VisionMonitorPanel() {
  const [isRunning, setIsRunning] = useState(false)
  const [isBusy, setIsBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [frameSrc, setFrameSrc] = useState<string | null>(null)
  const [personCount, setPersonCount] = useState(0)
  const [detections, setDetections] = useState<VisionDetection[]>([])
  const [modeLabel, setModeLabel] = useState<'idle' | 'webcam' | 'image'>('idle')
  const fileInputRef = useRef<HTMLInputElement | null>(null)

  const syncFrame = useCallback(async () => {
    try {
      const data = await getVisionFrame()
      setIsRunning(data.running)
      setPersonCount(data.person_count)
      setDetections(data.detections)
      if (data.frame_base64) {
        setFrameSrc(data.frame_base64)
        setModeLabel(data.running ? 'webcam' : 'image')
      }
      if (data.error) {
        setError(data.error)
      }
    } catch (err) {
      setError(getErrorMessage(err))
      setIsRunning(false)
    }
  }, [])

  useEffect(() => {
    void getVisionStatus()
      .then((status) => {
        setIsRunning(status.running)
        setPersonCount(status.person_count)
        setDetections(status.detections)
        if (status.running) {
          setModeLabel('webcam')
        }
        if (status.error) {
          setError(status.error)
        }
      })
      .catch(() => {
        // Ignore initial status failure when backend is still starting
      })
  }, [])

  useEffect(() => {
    if (!isRunning) return
    let cancelled = false

    const tick = async () => {
      if (cancelled) return
      await syncFrame()
    }

    void tick()
    const intervalId = window.setInterval(() => {
      void tick()
    }, 350)

    return () => {
      cancelled = true
      window.clearInterval(intervalId)
    }
  }, [isRunning, syncFrame])

  const handleStartCamera = async () => {
    if (isBusy) return
    setIsBusy(true)
    setError(null)
    try {
      const status = await startVisionCamera(0)
      setIsRunning(status.running)
      setPersonCount(status.person_count)
      setDetections(status.detections)
      setModeLabel('webcam')
      await syncFrame()
    } catch (err) {
      setError(getErrorMessage(err))
      setIsRunning(false)
    } finally {
      setIsBusy(false)
    }
  }

  const handleStopCamera = async () => {
    if (isBusy) return
    setIsBusy(true)
    setError(null)
    try {
      const status = await stopVisionCamera()
      setIsRunning(status.running)
      setModeLabel('idle')
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setIsBusy(false)
    }
  }

  const handleImageUpload = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return

    const reader = new FileReader()
    reader.onload = async () => {
      const result = typeof reader.result === 'string' ? reader.result : ''
      if (!result) return

      setIsBusy(true)
      setError(null)
      try {
        if (isRunning) {
          await stopVisionCamera()
          setIsRunning(false)
        }
        const detectionResult = await detectVisionImage(result)
        setFrameSrc(detectionResult.annotated_image_base64)
        setPersonCount(detectionResult.person_count)
        setDetections(detectionResult.detections)
        setModeLabel('image')
      } catch (err) {
        setError(getErrorMessage(err))
      } finally {
        setIsBusy(false)
        if (fileInputRef.current) {
          fileInputRef.current.value = ''
        }
      }
    }
    reader.readAsDataURL(file)
  }

  return (
    <div style={{ display: 'grid', gap: '20px' }}>
      <section className="panel">
        <div className="panel-heading" style={{ flexWrap: 'wrap', gap: '12px' }}>
          <div className="ai-title">
            <div className="ai-avatar" style={{ background: '#e8f5ee', color: '#1b7f4b' }}>
              <Video size={18} />
            </div>
            <div>
              <h2>Live Reception Vision Monitor</h2>
              <p>Pretrained YOLOv8n + OpenCV person detection (no face recognition)</p>
            </div>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
            <span className={`status-badge ${isRunning ? 'status-green' : 'status-amber'}`}>
              {isRunning ? (
                <>
                  <span className="live-dot" /> Camera Active
                </>
              ) : (
                'Camera Stopped'
              )}
            </span>
            {!isRunning ? (
              <button
                type="button"
                className="button button-primary"
                onClick={handleStartCamera}
                disabled={isBusy}
              >
                {isBusy ? <LoaderCircle size={15} className="animate-spin" /> : <Camera size={15} />}
                Start camera
              </button>
            ) : (
              <button
                type="button"
                className="button button-danger"
                onClick={handleStopCamera}
                disabled={isBusy}
              >
                {isBusy ? <LoaderCircle size={15} className="animate-spin" /> : <CameraOff size={15} />}
                Stop camera
              </button>
            )}
            <label className="button button-outline" style={{ cursor: 'pointer' }}>
              <Upload size={15} />
              Test image
              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                onChange={handleImageUpload}
                style={{ display: 'none' }}
              />
            </label>
          </div>
        </div>

        <div
          style={{
            marginBottom: '16px',
            padding: '10px 12px',
            borderRadius: '8px',
            background: '#f2f7fb',
            border: '1px solid #d7e6f2',
            color: '#2c587a',
            fontSize: '11.5px',
            display: 'flex',
            alignItems: 'center',
            gap: '8px',
          }}
        >
          <ShieldCheck size={15} style={{ flexShrink: 0 }} />
          <span>
            <strong>Privacy Notice:</strong> Detects person presence and bounding boxes only for reception occupancy awareness. No facial recognition or identity tracking is performed.
          </span>
        </div>

        {error && (
          <div
            style={{
              marginBottom: '16px',
              padding: '10px 12px',
              borderRadius: '8px',
              background: '#fff4f4',
              border: '1px solid #f4c9cc',
              color: '#a3282f',
              fontSize: '12px',
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
            }}
          >
            <AlertTriangle size={15} style={{ flexShrink: 0 }} />
            <span>
              <strong>Camera Notice:</strong> {error} You can still test YOLOv8n detection by clicking <strong>Test image</strong>.
            </span>
          </div>
        )}

        <div className="content-grid two-col" style={{ alignItems: 'start' }}>
          <div
            style={{
              borderRadius: '10px',
              overflow: 'hidden',
              border: '1px solid #dce5ee',
              background: '#0f172a',
              minHeight: '300px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              position: 'relative',
            }}
          >
            {frameSrc ? (
              <img
                src={frameSrc}
                alt="YOLOv8n person detection feed"
                style={{ width: '100%', height: 'auto', maxHeight: '420px', objectFit: 'contain', display: 'block' }}
              />
            ) : (
              <div style={{ textAlign: 'center', color: '#94a3b8', padding: '32px' }}>
                <Camera size={36} style={{ margin: '0 auto 10px', opacity: 0.7 }} />
                <div style={{ fontWeight: 600, color: '#e2e8f0', marginBottom: '4px' }}>
                  Camera feed is idle
                </div>
                <div style={{ fontSize: '12px' }}>
                  Click <strong>Start camera</strong> for live OpenCV capture or <strong>Test image</strong> to run YOLOv8n on a photo.
                </div>
              </div>
            )}
          </div>

          <div className="panel" style={{ margin: 0, background: '#f8fafc' }}>
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '14px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <Users size={18} color="#2878d7" />
                <strong>Detection Summary</strong>
              </div>
              <span className="status-badge status-blue">
                {modeLabel === 'webcam' ? 'Live Webcam' : modeLabel === 'image' ? 'Image Test' : 'Standby'}
              </span>
            </div>

            <div className="summary-row">
              <span>Persons detected</span>
              <strong style={{ fontSize: '18px', color: personCount > 0 ? '#1b7f4b' : '#475569' }}>
                {personCount}
              </strong>
            </div>
            <div className="summary-row">
              <span>Model</span>
              <strong>YOLOv8n (COCO person)</strong>
            </div>

            <div style={{ marginTop: '14px' }}>
              <strong style={{ fontSize: '12px', display: 'block', marginBottom: '8px', color: '#334155' }}>
                Bounding Boxes ({detections.length})
              </strong>
              {detections.length === 0 ? (
                <p style={{ fontSize: '12px', color: '#64748b', margin: 0 }}>
                  No persons detected in the current frame.
                </p>
              ) : (
                <div style={{ display: 'grid', gap: '8px', maxHeight: '220px', overflowY: 'auto' }}>
                  {detections.map((det, idx) => (
                    <div
                      key={`${idx}-${det.box_xyxy.join('-')}`}
                      style={{
                        padding: '8px 10px',
                        borderRadius: '6px',
                        background: '#ffffff',
                        border: '1px solid #e2e8f0',
                        fontSize: '11.5px',
                        display: 'flex',
                        justifyContent: 'space-between',
                        gap: '8px',
                      }}
                    >
                      <span>
                        <strong>Person #{idx + 1}</strong> · {Math.round(det.confidence * 100)}% conf
                      </span>
                      <span style={{ color: '#64748b', fontFamily: 'monospace' }}>
                        [{det.box_xyxy.join(', ')}]
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
