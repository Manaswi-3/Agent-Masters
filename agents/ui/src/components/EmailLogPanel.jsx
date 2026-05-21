import React, { useState } from 'react'
import { Mail, CheckCircle, XCircle, Clock } from 'lucide-react'

const STATUS_CONFIG = {
  Sent:    { icon: CheckCircle, color: '#059669', bg: '#d1fae5', border: '#a7f3d0' },
  Failed:  { icon: XCircle,     color: '#e11d48', bg: '#ffe4e6', border: '#fecdd3' },
  Pending: { icon: Clock,       color: '#475569', bg: '#f1f5f9', border: '#e2e8f0' },
}

const INTERVAL_COLORS = {
  'Overdue': { text: '#dc2626', bg: '#fee2e2' },
  '7 Days':  { text: '#d97706', bg: '#fef3c7' },
  '15 Days': { text: '#ca8a04', bg: '#fef08a' },
  '30 Days': { text: '#2563eb', bg: '#dbeafe' },
}

export default function EmailLogPanel({ data }) {
  const [filter, setFilter] = useState('All')

  const filtered = filter === 'All' ? data : data.filter(e => e.status === filter)

  if (!data.length) return (
    <div className="rounded-2xl p-16 text-center bg-white border border-slate-200 shadow-sm">
      <Mail className="w-12 h-12 text-slate-400 mx-auto mb-4" />
      <p className="text-slate-900 font-semibold text-lg">No email dispatch records.</p>
      <p className="text-slate-500 text-sm mt-1">Email logs appear after the agent runs.</p>
    </div>
  )

  return (
    <div className="space-y-5">

      {/* Header + Filter */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h2 className="text-slate-900 font-bold text-xl">Email Dispatch Log</h2>
          <p className="text-slate-500 text-sm mt-0.5">{data.length} total dispatch records</p>
        </div>
        <div className="flex gap-2 flex-wrap bg-white p-1 rounded-xl border border-slate-200 shadow-sm">
          {['All', 'Sent', 'Failed', 'Pending'].map(s => (
            <button key={s} onClick={() => setFilter(s)}
                    className={`px-4 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200
                                ${filter === s 
                                  ? 'bg-purple-600 text-white shadow-md' 
                                  : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'}`}>
              {s}
            </button>
          ))}
        </div>
      </div>

      {/* Rows */}
      <div className="grid gap-3">
        {filtered.map((entry, i) => {
          const cfg  = STATUS_CONFIG[entry.status] || STATUS_CONFIG.Pending
          const Icon = cfg.icon

          return (
            <div key={i} className="rounded-xl p-5 flex items-start gap-4 transition-all duration-200 hover:shadow-md bg-white border border-slate-200 shadow-sm">

              {/* Status icon */}
              <div className="w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 shadow-sm"
                   style={{ background: cfg.bg, border: `1px solid ${cfg.border}` }}>
                <Icon className="w-5 h-5" style={{ color: cfg.color }} />
              </div>

              {/* Content */}
              <div className="flex-1 min-w-0">
                {/* Project + interval */}
                <div className="flex items-center gap-3 flex-wrap">
                  <span className="text-slate-900 font-bold text-sm">{entry.project_name}</span>
                  <span className="mono text-xs font-medium text-slate-500">{entry.project_id}</span>
                  <span className="inline-flex items-center justify-center whitespace-nowrap min-w-max text-xs font-bold px-3 py-1 rounded-full shadow-sm"
                        style={{
                          color:      INTERVAL_COLORS[entry.interval_label]?.text || '#475569',
                          background: INTERVAL_COLORS[entry.interval_label]?.bg   || '#f1f5f9',
                          border:     `1px solid ${INTERVAL_COLORS[entry.interval_label]?.text}30`
                        }}>
                    {entry.interval_label}
                  </span>
                </div>

                {/* Timestamp */}
                {entry.attempted_at && (
                  <p className="text-xs font-medium text-slate-500 mt-1.5 flex items-center gap-1.5">
                    <Clock className="w-3 h-3" />
                    {new Date(entry.attempted_at).toLocaleString()}
                  </p>
                )}

                {/* Error message (only for failed) */}
                {entry.error_msg && entry.status === 'Failed' && (
                  <div className="mt-3 text-xs text-red-700 font-medium mono bg-red-50 border border-red-100 px-3 py-2 rounded-lg shadow-inner">
                    ⚠ {entry.error_msg}
                  </div>
                )}
              </div>

              {/* Status pill */}
              <span className="inline-flex items-center justify-center whitespace-nowrap min-w-max text-xs font-bold px-3 py-1 rounded-full flex-shrink-0 shadow-sm"
                    style={{ background: cfg.bg, color: cfg.color, border: `1px solid ${cfg.border}` }}>
                {entry.status}
              </span>
            </div>
          )
        })}
      </div>
    </div>
  )
}