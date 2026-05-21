import React, { useState } from 'react'
import { AlertTriangle, CheckCircle, XCircle, Minus } from 'lucide-react'

const INTERVAL_COLORS = {
  'Overdue':  { bg: '#fee2e2', text: '#dc2626', border: '#fca5a5' },
  '7 Days':   { bg: '#fef3c7', text: '#d97706', border: '#fcd34d' },
  '15 Days':  { bg: '#fef08a', text: '#ca8a04', border: '#fde047' },
  '30 Days':  { bg: '#dbeafe', text: '#2563eb', border: '#bfdbfe' },
}

const EMAIL_STATUS = {
  Sent:    { icon: CheckCircle, color: '#059669', bg: '#d1fae5' },
  Failed:  { icon: XCircle,     color: '#e11d48', bg: '#ffe4e6' },
  Pending: { icon: Minus,       color: '#475569', bg: '#f1f5f9' },
}

function IntervalBadge({ label }) {
  const c = INTERVAL_COLORS[label] || INTERVAL_COLORS['30 Days']
  return (
    <span className="inline-flex items-center justify-center whitespace-nowrap min-w-max px-3 py-1 rounded-full text-xs font-bold shadow-sm"
          style={{ background: c.bg, color: c.text, border: `1px solid ${c.border}` }}>
      {label}
    </span>
  )
}

function EmailStatusBadge({ status }) {
  const s = EMAIL_STATUS[status] || EMAIL_STATUS.Pending
  const Icon = s.icon
  return (
    <span className="inline-flex items-center justify-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold whitespace-nowrap min-w-max shadow-sm"
          style={{ background: s.bg, color: s.color, border: `1px solid ${s.color}40` }}>
      <Icon className="w-3.5 h-3.5" /> {status}
    </span>
  )
}

export default function ExtensionPendingDashboard({ data }) {
  const [filter, setFilter] = useState('All')
  const labels = ['All', 'Overdue', '7 Days', '15 Days', '30 Days']

  const filtered = filter === 'All' ? data : data.filter(r => r.interval_label === filter)

  if (!data.length) return (
    <div className="rounded-2xl p-16 text-center bg-white border border-slate-200 shadow-sm">
      <AlertTriangle className="w-12 h-12 text-slate-400 mx-auto mb-4" />
      <p className="text-slate-900 font-semibold text-lg">No projects in extension window.</p>
      <p className="text-slate-500 text-sm mt-1">Run the agent to fetch latest data.</p>
    </div>
  )

  return (
    <div className="space-y-5">
      {/* Header + Filter */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h2 className="text-slate-900 font-bold text-xl">Extension Pending Dashboard</h2>
          <p className="text-slate-500 text-sm mt-0.5">{filtered.length} projects requiring extension decisions</p>
        </div>
        <div className="flex gap-2 flex-wrap bg-white p-1 rounded-xl border border-slate-200 shadow-sm">
          {labels.map(l => (
            <button key={l} onClick={() => setFilter(l)}
                    className={`px-4 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200
                                ${filter === l 
                                  ? 'bg-purple-600 text-white shadow-md' 
                                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'}`}>
              {l}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      <div className="rounded-2xl overflow-hidden bg-white border border-slate-200 shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {['Project ID','Project Name','Client','End Date','Days','PM','DM','Interval','Email Status'].map(h => (
                  <th key={h} className="px-5 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {filtered.map((row, i) => (
                <tr key={row.project_id}
                    className="transition-colors hover:bg-slate-50 border-b border-slate-100 last:border-none">
                  <td className="px-5 py-4 mono text-sm text-slate-500 font-medium">{row.project_id}</td>
                  <td className="px-5 py-4 text-sm text-slate-900 font-semibold whitespace-nowrap">{row.project_name}</td>
                  <td className="px-5 py-4 text-sm text-slate-600">{row.client}</td>
                  <td className="px-5 py-4 mono text-sm text-slate-500 whitespace-nowrap">{row.end_date}</td>
                  <td className="px-5 py-4">
                    <span className={`mono text-sm font-bold ${row.days_remaining < 0 ? 'text-red-600' : row.days_remaining <= 7 ? 'text-amber-600' : 'text-slate-600'}`}>
                      {row.days_remaining < 0 ? `+${Math.abs(row.days_remaining)}` : row.days_remaining}
                    </span>
                  </td>
                  <td className="px-5 py-4 text-sm text-slate-600 whitespace-nowrap">{row.pm_name}</td>
                  <td className="px-5 py-4 text-sm text-slate-600 whitespace-nowrap">{row.dm_name}</td>
                  <td className="px-5 py-4"><IntervalBadge label={row.interval_label} /></td>
                  <td className="px-5 py-4"><EmailStatusBadge status={row.email_status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}