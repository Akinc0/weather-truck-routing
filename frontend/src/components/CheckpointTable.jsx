import { memo } from 'react'
import { formatTime } from '../lib/format.js'
import { RISKS } from '../lib/risk.js'

function CheckpointTable({ route, onFocus }) {
  return (
    <section>
      <h2>Checkpoints on route {route.name}</h2>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Mile</th>
              <th>ETA</th>
              <th>Wind mph</th>
              <th>Rain in/hr</th>
              <th>Snow in/hr</th>
              <th>Risk</th>
            </tr>
          </thead>
          <tbody>
            {route.checkpoints.map((point) => (
              <tr key={point.mile}>
                <td>
                  <button type="button" className="link" onClick={() => onFocus(point)}>
                    {Math.round(point.mile)}
                  </button>
                </td>
                <td>{formatTime(point.eta)}</td>
                <td>{Math.round(point.weather.wind)}</td>
                <td>{point.weather.rain.toFixed(2)}</td>
                <td>{point.weather.snow.toFixed(2)}</td>
                <td>
                  <span className="dot" style={{ background: RISKS[point.risk].color }} />
                  {RISKS[point.risk].label}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export default memo(CheckpointTable)
