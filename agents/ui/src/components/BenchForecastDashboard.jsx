import React from 'react'
import { Users } from 'lucide-react'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts'

const COLORS = ['#7c3aed','#9333ea','#a855f7','#c084fc','#d8b4fe','#e9d5ff']

export default function BenchForecastDashboard({ data }) {
  if (!data.length) return (
    <div className="rounded-2xl p-16 text-center bg-white border border-slate-200 shadow-sm">
      <Users className="w-12 h-12 text-slate-400 mx-auto mb-4" />
      <p className="text-slate-900 font-semibold text-lg">No bench forecast data available.</p>
      <p className="text-slate-500 text-sm mt-1">Run the agent to generate forecast.</p>
    </div>
  )

  // Group by project for chart — count real employee rows per project
  const projectGroups = data.reduce((acc, r) => {
    if (!acc[r.project_name]) acc[r.project_name] = 0
    acc[r.project_name]++
    return acc
  }, {})
  
  // Filter out zero-count entries and sort descending by count
  const chartData = Object.entries(projectGroups)
    .filter(([, count]) => count > 0)
    .sort((a, b) => b[1] - a[1])
    .map(([name, count]) => ({ name, count }))

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-slate-900 font-bold text-xl">Bench Forecast Dashboard</h2>
        <p className="text-slate-500 text-sm mt-0.5">{data.length} resources at bench risk across {chartData.length} projects</p>
      </div>

      {/* Chart */}
      <div className="rounded-2xl p-6 bg-white border border-slate-200 shadow-sm">
        <h3 className="text-sm font-semibold text-slate-500 uppercase tracking-wider mb-6">Resources at Risk by Project</h3>
        <ResponsiveContainer width="100%" height={180}>
          <BarChart data={chartData} barSize={36} margin={{ top: 10, right: 10, left: -20, bottom: 10 }}>
            <XAxis dataKey="name" tick={false} axisLine={false} tickLine={false} />
            <YAxis tick={{ fill: '#64748b', fontSize: 11, fontWeight: 500 }} axisLine={false} tickLine={false} allowDecimals={false} />
            <Tooltip
              contentStyle={{ background: '#ffffff', border: '1px solid #e2e8f0', borderRadius: '8px', color: '#0f172a', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
              cursor={{ fill: '#f8fafc' }}
            />
            <Bar dataKey="count" radius={[6,6,0,0]}>
              {chartData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* Table */}
      <div className="rounded-2xl overflow-hidden bg-white border border-slate-200 shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200">
                {['Employee ID','Employee Name','Role','Project','Allocation %','Projected Bench Date'].map(h => (
                  <th key={h} className="px-5 py-4 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider whitespace-nowrap">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((row, i) => (
                <tr key={`${row.employee_id}-${row.project_id}-${i}`}
                    className="transition-colors hover:bg-slate-50 border-b border-slate-100 last:border-none">
                  <td className="px-5 py-4 mono text-sm text-slate-500 font-medium">{row.employee_id}</td>
                  <td className="px-5 py-4 text-sm text-slate-900 font-semibold">{row.employee_name}</td>
                  <td className="px-5 py-4 text-sm text-slate-600">{row.role}</td>
                  <td className="px-5 py-4 text-sm text-slate-600 whitespace-nowrap">{row.project_name}</td>
                  <td className="px-5 py-4">
                    <div className="flex items-center gap-3">
                      <div className="flex-1 h-2 rounded-full bg-slate-100 max-w-[100px] overflow-hidden">
                        <div className="h-full rounded-full bg-purple-500"
                             style={{ width: `${row.allocation_pct}%` }} />
                      </div>
                      <span className="mono text-sm font-medium text-slate-600 w-12">{row.allocation_pct}%</span>
                    </div>
                  </td>
                  <td className="px-5 py-4 mono text-sm text-red-600 font-semibold">{row.projected_bench_date}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}