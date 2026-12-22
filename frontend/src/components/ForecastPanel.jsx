import { useEffect, useState } from 'react'
import { formatTime } from '../lib/format.js'
import { RISKS } from '../lib/risk.js'

const HOURS = 48
const HOURS_PER_SECOND = 4
const LAYERS = [
  ['risk', 'Overall'],
  ['wind', 'Wind'],
  ['rain', 'Rain'],
  ['snow', 'Snow'],
]

export default function ForecastPanel({ departure, hour, layer, status, onHour, onLayer }) {
  const [playing, setPlaying] = useState(false)

  useEffect(() => {
    if (!playing) return
    let frame
    let last = performance.now()
    const tick = (now) => {
      const passed = ((now - last) / 1000) * HOURS_PER_SECOND
      last = now
      onHour((current) => Math.min(HOURS, current + Math.max(0, passed)))
      frame = requestAnimationFrame(tick)
    }
    frame = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(frame)
  }, [playing, onHour])

  useEffect(() => {
    if (hour >= HOURS) setPlaying(false)
  }, [hour])

  function toggle() {
    if (!playing && hour >= HOURS) onHour(0)
    setPlaying(!playing)
  }

  const shown = Math.round(hour)
  const time = new Date(departure).getTime() + shown * 3600000

  return (
    <div className="forecast">
      <div className="forecast-top">
        <div className="layers" role="group" aria-label="Heatmap layer">
          {LAYERS.map(([value, label]) => (
            <button
              key={value}
              type="button"
              aria-pressed={layer === value}
              onClick={() => onLayer(value)}
            >
              {label}
            </button>
          ))}
        </div>
        <span className="forecast-time">
          <b>+{shown} h</b> {formatTime(time)}
        </span>
      </div>
      <div className="forecast-slider">
        <button type="button" className="play" onClick={toggle} disabled={status !== 'ready'}>
          {playing ? 'Pause' : 'Play'}
        </button>
        <input
          type="range"
          min="0"
          max={HOURS}
          step="1"
          value={shown}
          disabled={status !== 'ready'}
          aria-label="Hours after departure"
          aria-valuetext={`${shown} hours after departure`}
          onChange={(event) => {
            setPlaying(false)
            onHour(Number(event.target.value))
          }}
        />
      </div>
      <div className="legend">
        {RISKS.map((risk) => (
          <span key={risk.label}>
            <i style={{ background: risk.color }} />
            {risk.label}
          </span>
        ))}
      </div>
      {status === 'loading' && <p className="hint">Loading heatmap...</p>}
      {status !== 'ready' && status !== 'loading' && <p className="error">{status}</p>}
    </div>
  )
}
