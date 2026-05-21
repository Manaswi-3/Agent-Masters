import React, { useState, useEffect, useCallback } from 'react'
import axios from 'axios'
import {
  PlayCircle, RefreshCw, Clock,
  AlertTriangle, CheckCircle, XCircle, Loader2,
  Users, Mail, Zap,
} from 'lucide-react'
import StatsBar from './components/StatsBar'
import ExtensionPendingDashboard from './components/ExtensionPendingDashboard'
import BenchForecastDashboard from './components/BenchForecastDashboard'
import EmailLogPanel from './components/EmailLogPanel'

const TABS = [
  { id: 'extension', label: 'Extension Pending', icon: AlertTriangle },
  { id: 'bench',     label: 'Bench Forecast',    icon: Users },
  { id: 'email',     label: 'Email Log',          icon: Mail },
]

export default function App() {
  const [activeTab,     setActiveTab]     = useState('extension')
  const [running,       setRunning]       = useState(false)
  const [runStatus,     setRunStatus]     = useState(null)   // 'success'|'error'|null
  const [metadata,      setMetadata]      = useState(null)
  const [extPending,    setExtPending]    = useState([])
  const [benchForecast, setBenchForecast] = useState([])
  const [emailLog,      setEmailLog]      = useState([])
  const [lastRefresh,   setLastRefresh]   = useState(null)
  const [loading,       setLoading]       = useState(false)

  const fetchAll = useCallback(async () => {
    setLoading(true)
    try {
      const [meta, ext, bench, email] = await Promise.all([
        axios.get('/api/metadata'),
        axios.get('/api/extension-pending'),
        axios.get('/api/bench-forecast'),
        axios.get('/api/email-log'),
      ])
      setMetadata(meta.data)
      setExtPending(ext.data)
      setBenchForecast(bench.data)
      setEmailLog(email.data)
      setLastRefresh(new Date().toLocaleTimeString())
    } catch (err) {
      console.error('Fetch error:', err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { fetchAll() }, [fetchAll])

  const handleRun = async () => {
    setRunning(true)
    setRunStatus(null)
    try {
      await axios.post('/api/run')
      setRunStatus('success')
      await fetchAll()
    } catch {
      setRunStatus('error')
    } finally {
      setRunning(false)
      setTimeout(() => setRunStatus(null), 4000)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50">

      {/* ── TOP NAV ───────────────────────────────────────────────────── */}
      <nav className="sticky top-0 z-50 bg-white border-b border-slate-200 shadow-sm">
        <div className="max-w-[1400px] mx-auto px-6 py-4 flex items-center justify-between">

          {/* Logo */}
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl flex items-center justify-center shadow-sm"
                 style={{ background: 'linear-gradient(135deg, #7c3aed, #a855f7)' }}>
              <Zap className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="text-slate-900 font-bold text-lg leading-none">PEA Agent</div>
              <div className="text-slate-500 text-xs font-medium mt-0.5">
                Project Extension Agent
              </div>
            </div>
          </div>

          {/* Controls */}
          <div className="flex items-center gap-4">
            {lastRefresh && (
              <span className="text-slate-500 text-xs flex items-center gap-1 font-medium">
                <Clock className="w-3.5 h-3.5" /> {lastRefresh}
              </span>
            )}
            <button onClick={fetchAll} disabled={loading}
                    className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium
                               text-slate-600 border border-slate-200 hover:bg-slate-50 hover:text-purple-600
                               hover:border-purple-200 transition-all duration-200 disabled:opacity-50 shadow-sm">
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
            <button onClick={handleRun} disabled={running}
                    className="flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-semibold
                               text-white shadow-md hover:shadow-lg transition-all duration-200 disabled:opacity-60"
                    style={{ background: running ? '#6d28d9' : 'linear-gradient(135deg, #7c3aed, #9333ea)' }}>
              {running
                ? <><Loader2 className="w-4 h-4 animate-spin" /> Running…</>
                : <><PlayCircle className="w-4 h-4" /> Run Agent</>
              }
            </button>
          </div>
        </div>

        {/* Run status toast */}
        {runStatus && (
          <div className={`text-center py-2 text-sm font-medium transition-all shadow-inner
            ${runStatus === 'success' ? 'bg-emerald-50 text-emerald-700 border-b border-emerald-200' : 'bg-red-50 text-red-700 border-b border-red-200'}`}>
            {runStatus === 'success'
              ? <><CheckCircle className="inline w-4 h-4 mr-1" /> Agent run completed successfully!</>
              : <><XCircle    className="inline w-4 h-4 mr-1" /> Agent run failed. Check server logs.</>
            }
          </div>
        )}
      </nav>

      {/* ── MAIN CONTENT ──────────────────────────────────────────────── */}
      <main className="max-w-[1400px] mx-auto px-6 py-8 space-y-8">

        <StatsBar
          metadata={metadata}
          extCount={extPending.length}
          benchCount={benchForecast.length}
          emailLog={emailLog}
        />

        {/* Tabs */}
        <div className="flex gap-1 p-1.5 rounded-xl w-fit bg-white border border-slate-200 shadow-sm">
          {TABS.map(({ id, label, icon: Icon }) => (
            <button key={id} onClick={() => setActiveTab(id)}
                    className={`flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-medium
                                transition-all duration-200 ${
                      activeTab === id
                        ? 'bg-purple-600 text-white shadow-md'
                        : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    }`}>
              <Icon className="w-4 h-4" />
              {label}
              {id === 'extension' && extPending.length > 0 && (
                <span className={`ml-1 px-2 py-0.5 rounded-full text-xs font-bold 
                                 ${activeTab === id ? 'bg-white/20 text-white' : 'bg-red-100 text-red-600'}`}>
                  {extPending.length}
                </span>
              )}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        <div className="fade-in">
          {activeTab === 'extension' && <ExtensionPendingDashboard data={extPending} />}
          {activeTab === 'bench'     && <BenchForecastDashboard    data={benchForecast} />}
          {activeTab === 'email'     && <EmailLogPanel             data={emailLog} />}
        </div>
      </main>
    </div>
  )
}