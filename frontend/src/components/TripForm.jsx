import { useState } from 'react'
import { toLocalInput } from '../lib/format.js'
import PlaceInput from './PlaceInput.jsx'

const DAY = 24 * 60 * 60 * 1000

function nextHour() {
  const date = new Date()
  date.setHours(date.getHours() + 1, 0, 0, 0)
  return toLocalInput(date)
}

export default function TripForm({ loading, onSubmit }) {
  const [origin, setOrigin] = useState(null)
  const [destination, setDestination] = useState(null)
  const [departure, setDeparture] = useState(nextHour)
  const [load, setLoad] = useState('35000')
  const [interval, setInterval] = useState(25)
  const [error, setError] = useState('')

  function submit(event) {
    event.preventDefault()
    if (!origin || !destination) {
      setError('Choose the origin and destination from the suggestions.')
      return
    }
    setError('')
    onSubmit({
      origin: { lat: origin.lat, lon: origin.lon },
      destination: { lat: destination.lat, lon: destination.lon },
      departure: new Date(departure).toISOString(),
      load_lb: Number(load),
      interval,
    })
  }

  return (
    <form className="trip-form" onSubmit={submit}>
      <PlaceInput label="Origin" placeholder="Chicago, IL" place={origin} onChange={setOrigin} />
      <PlaceInput
        label="Destination"
        placeholder="Denver, CO"
        place={destination}
        onChange={setDestination}
      />
      <div className="field-row">
        <div className="field">
          <label htmlFor="departure">Departure (your local time)</label>
          <input
            id="departure"
            type="datetime-local"
            required
            value={departure}
            min={toLocalInput(new Date())}
            max={toLocalInput(new Date(Date.now() + 5 * DAY))}
            onChange={(event) => setDeparture(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="load">Load weight (lb)</label>
          <input
            id="load"
            type="number"
            required
            min="0"
            max="80000"
            value={load}
            onChange={(event) => setLoad(event.target.value)}
          />
        </div>
      </div>
      <fieldset className="choices">
        <legend>Check weather every</legend>
        {[10, 25, 50].map((miles) => (
          <label key={miles}>
            <input
              type="radio"
              name="interval"
              checked={interval === miles}
              onChange={() => setInterval(miles)}
            />
            <span>{miles} mi</span>
          </label>
        ))}
      </fieldset>
      {error && <p className="error">{error}</p>}
      <button className="primary" disabled={loading}>
        {loading ? 'Checking routes and weather...' : 'Find routes'}
      </button>
    </form>
  )
}
