'use client'

import { useState, type FormEvent } from 'react'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock3,
  LoaderCircle,
  MessageCircle,
  RefreshCw,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Stethoscope,
} from 'lucide-react'

import { FastApiError, postTriage, type TriageResponse } from '@/lib/api/fastapi'

type AiTriagePanelProps = {
  onNavigate?: (view: any) => void
  fullPage?: boolean
}

type TriageHistoryItem = {
  id: string
  timestamp: string
  symptoms: string
  result: TriageResponse
}

function getErrorMessage(error: unknown): string {
  if (error instanceof FastApiError) return error.message
  if (error instanceof Error) return error.message
  return 'Unable to process symptom triage. Please verify your connection or try again.'
}

export default function AiTriagePanel({ onNavigate, fullPage = false }: AiTriagePanelProps) {
  const [symptoms, setSymptoms] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [currentResult, setCurrentResult] = useState<TriageResponse | null>(null)
  const [history, setHistory] = useState<TriageHistoryItem[]>([])

  const sampleSymptoms = [
    { label: 'Chest Pain', text: 'Sudden crushing chest pain radiating to left arm and shortness of breath' },
    { label: 'High Fever', text: 'Persistent fever of 102°F with severe headache and body aches for 3 days' },
    { label: 'Mild Cold', text: 'Mild runny nose, sneezing, and slight throat tickle starting this morning' },
  ]

  const handleSubmit = async (e?: FormEvent) => {
    if (e) e.preventDefault()
    const trimmed = symptoms.trim()
    if (!trimmed || isLoading) return

    setIsLoading(true)
    setError(null)

    try {
      const response = await postTriage(trimmed)
      setCurrentResult(response)
      const newItem: TriageHistoryItem = {
        id: Date.now().toString(),
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        symptoms: trimmed,
        result: response,
      }
      setHistory((prev) => [newItem, ...prev.slice(0, 4)])
    } catch (err) {
      console.error('AI Triage error:', err)
      setError(getErrorMessage(err))
    } finally {
      setIsLoading(false)
    }
  }

  const handleReset = () => {
    setSymptoms('')
    setCurrentResult(null)
    setError(null)
  }

  const getPriorityBadge = (priority: 'emergency' | 'opd' | 'routine') => {
    switch (priority) {
      case 'emergency':
        return (
          <span className="status-badge status-red" style={{ gap: '6px', padding: '5px 10px', fontSize: '11px' }}>
            <AlertTriangle size={14} /> EMERGENCY PRIORITY
          </span>
        )
      case 'opd':
        return (
          <span className="status-badge status-amber" style={{ gap: '6px', padding: '5px 10px', fontSize: '11px' }}>
            <Clock3 size={14} /> OPD CONSULTATION
          </span>
        )
      case 'routine':
      default:
        return (
          <span className="status-badge status-green" style={{ gap: '6px', padding: '5px 10px', fontSize: '11px' }}>
            <ShieldCheck size={14} /> ROUTINE CARE
          </span>
        )
    }
  }

  return (
    <section className={`panel ${fullPage ? 'feature-hero' : 'ai-panel'}`} style={fullPage ? { marginBottom: '24px' } : undefined}>
      <div className="panel-heading" style={{ alignItems: 'flex-start' }}>
        <div className="ai-title">
          <div className="ai-avatar" style={{ background: '#eaf3fd', color: '#2878d7' }}>
            <Sparkles size={18} />
          </div>
          <div>
            <h2>Gemini AI Symptom Triage</h2>
            <p>Intelligent clinical urgency assessment & queue routing assistance</p>
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span className="status-badge status-green">
            <span className="live-dot" /> Gemini 1.5 Flash
          </span>
          {currentResult && (
            <button
              className="button button-outline"
              style={{ padding: '4px 8px', fontSize: '10px' }}
              onClick={handleReset}
              title="Start a new assessment"
            >
              <RotateCcw size={12} /> New
            </button>
          )}
        </div>
      </div>

      {/* Mandatory Medical Assessment Disclaimer */}
      <div
        style={{
          marginBottom: '14px',
          padding: '8px 12px',
          borderRadius: '7px',
          background: '#fff9e6',
          border: '1px solid #f2dfa7',
          color: '#805d15',
          fontSize: '10.5px',
          lineHeight: '1.45',
          display: 'flex',
          alignItems: 'flex-start',
          gap: '8px',
        }}
      >
        <ShieldAlert size={15} style={{ flexShrink: 0, marginTop: '2px', color: '#b7791f' }} />
        <span>
          <strong>Clinical Safety Notice:</strong> AI Triage provides front-desk routing guidance based on reported symptoms. It is <em>informational only</em> and does not provide clinical diagnosis or replace professional medical assessment.
        </span>
      </div>

      {/* Active Triage Result Display */}
      {currentResult && (
        <div
          style={{
            marginBottom: '16px',
            padding: '14px',
            borderRadius: '9px',
            border:
              currentResult.priority === 'emergency'
                ? '1px solid #f4c9cc'
                : currentResult.priority === 'opd'
                ? '1px solid #f7dfbe'
                : '1px solid #c9ecdd',
            background:
              currentResult.priority === 'emergency'
                ? '#fff6f6'
                : currentResult.priority === 'opd'
                ? '#fffaf2'
                : '#f4fbf7',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '10px' }}>
            <span style={{ fontSize: '11px', fontWeight: 700, color: '#55697d', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Triage Assessment
            </span>
            {getPriorityBadge(currentResult.priority)}
          </div>

          <div style={{ fontSize: '12px', color: '#273849', lineHeight: '1.55', marginBottom: '12px' }}>
            <strong>Assessment Notes:</strong>
            <p style={{ margin: '4px 0 0', whiteSpace: 'pre-wrap' }}>{currentResult.notes || 'Assessment completed successfully.'}</p>
          </div>

          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', paddingTop: '8px', borderTop: '1px solid rgba(0,0,0,0.06)' }}>
            {currentResult.priority === 'emergency' ? (
              <button
                className="button button-danger"
                style={{ fontSize: '11px', padding: '6px 12px' }}
                onClick={() => onNavigate && onNavigate('Alerts')}
              >
                <AlertTriangle size={14} /> Route to Emergency Bay
              </button>
            ) : (
              <button
                className="button button-primary"
                style={{ fontSize: '11px', padding: '6px 12px' }}
                onClick={() => onNavigate && onNavigate('Appointments')}
              >
                <Stethoscope size={14} /> Schedule {currentResult.priority.toUpperCase()} Appointment
              </button>
            )}
            <button
              className="button button-outline"
              style={{ fontSize: '11px', padding: '6px 12px' }}
              onClick={handleReset}
            >
              Assess Next Patient
            </button>
          </div>
        </div>
      )}

      {/* Error state */}
      {error && (
        <div
          style={{
            marginBottom: '14px',
            padding: '10px 12px',
            borderRadius: '8px',
            background: '#fff2f2',
            border: '1px solid #f4c0c4',
            color: '#c83b46',
            fontSize: '11px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: '8px',
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertTriangle size={15} style={{ flexShrink: 0 }} />
            <span>{error}</span>
          </div>
          <button
            className="button button-outline"
            style={{ fontSize: '10px', padding: '3px 8px' }}
            onClick={() => handleSubmit()}
          >
            <RefreshCw size={12} /> Retry
          </button>
        </div>
      )}

      {/* Symptom Input Form */}
      <form onSubmit={handleSubmit}>
        <div style={{ marginBottom: '10px' }}>
          <label style={{ display: 'block', fontSize: '11px', fontWeight: 600, color: '#55697d', marginBottom: '6px' }}>
            Patient Symptoms & Chief Complaints:
          </label>
          <textarea
            value={symptoms}
            onChange={(e) => setSymptoms(e.target.value)}
            placeholder="E.g., Severe sudden chest pain radiating to shoulder, dizziness, shortness of breath..."
            disabled={isLoading}
            rows={fullPage ? 4 : 3}
            style={{
              width: '100%',
              borderRadius: '8px',
              border: '1px solid var(--line)',
              padding: '9px 12px',
              fontSize: '12px',
              fontFamily: 'inherit',
              color: 'var(--navy)',
              background: '#fff',
              resize: 'vertical',
              outline: 'none',
              boxSizing: 'border-box',
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) {
                handleSubmit()
              }
            }}
          />
        </div>

        {/* Quick Sample Symptoms presets */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '12px', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '10px', color: '#8899a6', fontWeight: 600 }}>Quick samples:</span>
          {sampleSymptoms.map((sample) => (
            <button
              key={sample.label}
              type="button"
              className="button button-outline"
              disabled={isLoading}
              style={{ padding: '3px 8px', fontSize: '10px', borderRadius: '6px' }}
              onClick={() => {
                setSymptoms(sample.text)
                setError(null)
              }}
            >
              {sample.label}
            </button>
          ))}
        </div>

        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: '10px' }}>
          <span style={{ fontSize: '10px', color: '#9aa9b8' }}>
            Press Ctrl+Enter to submit
          </span>
          <button
            type="submit"
            className="button button-primary"
            disabled={isLoading || !symptoms.trim()}
            style={{ minWidth: '130px', gap: '6px' }}
          >
            {isLoading ? (
              <>
                <LoaderCircle size={14} className="animate-spin" />
                <span>Evaluating...</span>
              </>
            ) : (
              <>
                <Sparkles size={14} />
                <span>Run AI Triage</span>
              </>
            )}
          </button>
        </div>
      </form>

      {/* Recent triage sessions history if present */}
      {history.length > 0 && (
        <div style={{ marginTop: '16px', paddingTop: '14px', borderTop: '1px solid var(--line)' }}>
          <span style={{ fontSize: '10.5px', fontWeight: 700, color: '#8293a3', textTransform: 'uppercase', letterSpacing: '0.06em', display: 'block', marginBottom: '8px' }}>
            Recent Triage Evaluations
          </span>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {history.map((item) => (
              <div
                key={item.id}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  padding: '7px 10px',
                  borderRadius: '7px',
                  background: '#f8fafc',
                  border: '1px solid #eef3f6',
                  fontSize: '11px',
                }}
              >
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', minWidth: 0 }}>
                  <span style={{ color: '#97a6b4', fontSize: '10px', flexShrink: 0 }}>{item.timestamp}</span>
                  <span style={{ color: '#384d63', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {item.symptoms}
                  </span>
                </div>
                <div style={{ flexShrink: 0, marginLeft: '8px' }}>
                  {item.result.priority === 'emergency' && (
                    <span className="status-badge status-red" style={{ fontSize: '9px', padding: '2px 6px' }}>Emergency</span>
                  )}
                  {item.result.priority === 'opd' && (
                    <span className="status-badge status-amber" style={{ fontSize: '9px', padding: '2px 6px' }}>OPD</span>
                  )}
                  {item.result.priority === 'routine' && (
                    <span className="status-badge status-green" style={{ fontSize: '9px', padding: '2px 6px' }}>Routine</span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
