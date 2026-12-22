import { useCallback, useEffect, useRef, useState } from 'react'
import CheckpointTable from './components/CheckpointTable.jsx'
import ForecastPanel from './components/ForecastPanel.jsx'
import MapView from './components/MapView.jsx'
import RouteList from './components/RouteList.jsx'
import TripForm from './components/TripForm.jsx'
import { loadHeatmap, planTrip } from './lib/api.js'

export default function App() {
  const [request, setRequest] = useState(null)
  const [trip, setTrip] = useState(null)
  const [selected, setSelected] = useState(null)
  const [heatmap, setHeatmap] = useState(null)
  const [heatmapStatus, setHeatmapStatus] = useState('loading')
  const [hour, setHour] = useState(0)
  const [layer, setLayer] = useState('risk')
  const [focus, setFocus] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const results = useRef(null)

  const selectRoute = useCallback((name) => {
    setFocus(null)
    setSelected(name)
  }, [])

  async function submit(values) {
    setLoading(true)
    setError('')
    setTrip(null)
    setHeatmap(null)
    setFocus(null)
    setHour(0)
    try {
      const plan = await planTrip(values)
      setRequest(values)
      setSelected(plan.recommendation.route ?? plan.routes[0].name)
      setTrip(plan)
    } catch (problem) {
      setError(problem.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (!trip) return
    results.current?.scrollIntoView({ block: 'nearest' })
    const controller = new AbortController()
    setHeatmapStatus('loading')
    loadHeatmap(
      {
        paths: trip.routes.map((route) => route.checkpoints.map(({ lat, lon }) => ({ lat, lon }))),
        departure: request.departure,
        load_lb: request.load_lb,
      },
      controller.signal,
    )
      .then((data) => {
        setHeatmap(data)
        setHeatmapStatus('ready')
      })
      .catch((problem) => {
        if (problem.name !== 'AbortError') setHeatmapStatus(problem.message)
      })
    return () => controller.abort()
  }, [trip, request])

  const route = trip?.routes.find((item) => item.name === selected)

  return (
    <div className="app">
      <aside>
        <header>
          <h1>Truck Route Weather</h1>
        </header>
        <TripForm loading={loading} onSubmit={submit} />
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {trip && (
          <div className="results" ref={results}>
            <RouteList trip={trip} selected={selected} onSelect={selectRoute} />
            <CheckpointTable route={route} onFocus={setFocus} />
          </div>
        )}
      </aside>
      <main>
        <MapView
          trip={trip}
          selected={selected}
          heatmap={heatmap}
          hour={hour}
          layer={layer}
          focus={focus}
          onSelect={selectRoute}
        />
        {trip && (
          <ForecastPanel
            departure={request.departure}
            hour={hour}
            layer={layer}
            status={heatmapStatus}
            onHour={setHour}
            onLayer={setLayer}
          />
        )}
      </main>
    </div>
  )
}
