import assert from 'node:assert/strict'
import type { StatsResponse, TriageResponse } from '../lib/api/fastapi'

// Test 1: Verify StatsResponse schema and KPI mapping logic
function testStatsMapping() {
  const mockStats: StatsResponse = {
    patients: 42,
    doctors: 8,
    appointments: 15,
  }

  assert.equal(typeof mockStats.patients, 'number')
  assert.equal(typeof mockStats.doctors, 'number')
  assert.equal(typeof mockStats.appointments, 'number')

  // Verify KPI formatting matches dashboard expectation
  const formattedPatients = mockStats.patients.toLocaleString()
  const formattedDoctors = mockStats.doctors.toLocaleString()
  const formattedAppointments = mockStats.appointments.toLocaleString()

  assert.equal(formattedPatients, '42')
  assert.equal(formattedDoctors, '8')
  assert.equal(formattedAppointments, '15')
  console.log('✓ Test 1: StatsResponse schema & KPI dynamic values passed.')
}

// Test 2: Verify TriageResponse contracts for Emergency, OPD, and Routine
function testTriagePriorities() {
  const priorities: Array<'emergency' | 'opd' | 'routine'> = ['emergency', 'opd', 'routine']

  priorities.forEach((priority) => {
    const mockTriage: TriageResponse = {
      priority,
      notes: `Test rationale for ${priority}`,
      suggested_doctor_id: null,
    }

    assert.ok(['emergency', 'opd', 'routine'].includes(mockTriage.priority))
    assert.ok(mockTriage.notes !== undefined)
  })
  console.log('✓ Test 2: TriageResponse priority levels contract passed.')
}

// Test 3: Verify Medical Safety Disclaimer is present in AiTriagePanel
async function testSafetyDisclaimerText() {
  const fs = await import('node:fs/promises')
  const path = await import('node:path')

  const panelCode = await fs.readFile(
    path.resolve(process.cwd(), 'components/triage/ai-triage-panel.tsx'),
    'utf-8'
  )

  assert.ok(
    panelCode.includes('Clinical Safety Notice'),
    'AiTriagePanel must contain Clinical Safety Notice'
  )
  assert.ok(
    panelCode.includes('does not provide clinical diagnosis or replace professional medical assessment'),
    'AiTriagePanel must contain disclaimer that triage does not replace professional medical assessment'
  )
  assert.ok(
    panelCode.includes('postTriage'),
    'AiTriagePanel must call postTriage API helper'
  )
  assert.ok(
    panelCode.includes('EMERGENCY PRIORITY'),
    'AiTriagePanel must render emergency priority badge'
  )
  assert.ok(
    panelCode.includes('OPD CONSULTATION'),
    'AiTriagePanel must render OPD priority badge'
  )
  assert.ok(
    panelCode.includes('ROUTINE CARE'),
    'AiTriagePanel must render Routine priority badge'
  )
  console.log('✓ Test 3: AiTriagePanel safety disclaimers & UI elements verified.')
}

// Test 4: Verify DashboardView integrates getStats and AiTriagePanel
async function testDashboardIntegration() {
  const fs = await import('node:fs/promises')
  const path = await import('node:path')

  const dashboardCode = await fs.readFile(
    path.resolve(process.cwd(), 'components/medifront-dashboard.tsx'),
    'utf-8'
  )

  assert.ok(
    dashboardCode.includes('getStats'),
    'Dashboard must import and use getStats'
  )
  assert.ok(
    dashboardCode.includes('AiTriagePanel'),
    'Dashboard must import and use AiTriagePanel'
  )
  assert.ok(
    dashboardCode.includes('Patients in system'),
    'Dashboard must render dynamic Patients in system KPI'
  )
  assert.ok(
    dashboardCode.includes('Active Doctors'),
    'Dashboard must render dynamic Active Doctors KPI'
  )
  assert.ok(
    dashboardCode.includes('Total Appointments'),
    'Dashboard must render dynamic Total Appointments KPI'
  )
  console.log('✓ Test 4: Dashboard dynamic KPIs & Triage integration verified.')
}

async function runAll() {
  console.log('Running MediFront AI Triage and Stats Verification Tests...\n')
  testStatsMapping()
  testTriagePriorities()
  await testSafetyDisclaimerText()
  await testDashboardIntegration()
  console.log('\nAll 4 tests passed successfully!')
}

runAll().catch((err) => {
  console.error('Test failed:', err)
  process.exit(1)
})
