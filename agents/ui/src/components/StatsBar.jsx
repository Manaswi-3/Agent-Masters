import React from 'react'
import { AlertTriangle, Users, Mail, CheckCircle, XCircle, Activity } from 'lucide-react'

function StatCard({ icon: Icon, label, value, color, subtext }) {
  return (
    <div className="flex-1 rounded-2xl p-6 relative overflow-hidden bg-white border border-slate-200 shadow-sm transition-shadow hover:shadow-md">
      <div className="absolute top-0 right-0 w-24 h-24 rounded-full opacity-10 -translate-y-8 translate-x-8"
           style={{ background: color }} />
      <div className="flex items-start justify-between">
        <div>
          <p className="text-slate-500 text-xs font-semibold uppercase tracking-wider">{label}</p>
          <p className="text-3xl font-bold text-slate-900 mt-1">{value ?? '—'}</p>
          {subtext && <p className="text-xs font-medium mt-1" style={{ color }}>{subtext}</p>}
        </div>
        <div className="w-12 h-12 rounded-xl flex items-center justify-center shadow-sm"
             style={{ background: `${color}15`, border: `1px solid ${color}30` }}>
          <Icon className="w-6 h-6" style={{ color }} />
        </div>
      </div>
    </div>
  )
}

export default function StatsBar({ metadata, extCount, benchCount, emailLog }) {
  const sent    = emailLog.filter(e => e.status === 'Sent').length
  const failed  = emailLog.filter(e => e.status === 'Failed').length

  return (
    <div className="flex gap-4 flex-wrap">
      <StatCard icon={AlertTriangle} label="Projects Flagged"   value={extCount}       color="#d97706" />
      <StatCard icon={Users}         label="Bench at Risk"      value={benchCount}     color="#dc2626" />
      <StatCard icon={CheckCircle}   label="Emails Sent"        value={sent}           color="#059669" />
      <StatCard icon={XCircle}       label="Emails Failed"      value={failed}         color="#e11d48" />
      <StatCard icon={Activity}      label="Last Run Duration"
                value={metadata?.duration_seconds != null ? `${metadata.duration_seconds.toFixed(1)}s` : '—'}
                color="#7c3aed"
                subtext={metadata?.run_at ? new Date(metadata.run_at).toLocaleString() : 'Not run yet'} />
    </div>
  )
}