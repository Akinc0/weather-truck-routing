import { memo } from 'react'
import { formatDuration, formatMiles, formatTime } from '../lib/format.js'
import { RISKS } from '../lib/risk.js'

function RouteCard({ route, selected, recommended, onSelect }) {
  const total = route.miles_by_risk.reduce((sum, miles) => sum + miles, 0)
  return (
    <button
      type="button"
      className="route-card"
      aria-pressed={selected}
      onClick={() => onSelect(route.name)}
    >
      <span className="route-title">
        <strong>Route {route.name}</strong>
        {recommended && <span className="tag">Recommended</span>}
        <span className="worst" style={{ '--risk': RISKS[route.worst_risk].color }}>
          Worst: {RISKS[route.worst_risk].label}
        </span>
      </span>
      <span className="route-numbers">
        <b>{formatDuration(route.duration_seconds)}</b>
        <span>{formatMiles(route.distance_miles)}</span>
        <span>Arrives {formatTime(route.arrival)}</span>
      </span>
      <span className="risk-bar">
        {route.miles_by_risk.map(
          (miles, risk) =>
            miles > 0 && (
              <span
                key={risk}
                style={{ width: `${(miles / total) * 100}%`, background: RISKS[risk].color }}
              />
            ),
        )}
      </span>
      <span className="risk-miles">
        {route.miles_by_risk.map(
          (miles, risk) =>
            miles > 0 && (
              <span key={risk}>
                {RISKS[risk].label} {formatMiles(miles)}
              </span>
            ),
        )}
        <span>Average risk {route.average_risk.toFixed(2)} of 4</span>
      </span>
    </button>
  )
}

function RouteList({ trip, selected, onSelect }) {
  const { routes, recommendation, truck_profile: truckProfile } = trip
  return (
    <section>
      <div className={recommendation.route ? 'advice' : 'advice blocked'}>
        <h2>
          {recommendation.route ? `Take route ${recommendation.route}` : 'Do not depart as planned'}
        </h2>
        <p>{recommendation.reason}</p>
      </div>
      {!truckProfile && (
        <p className="hint">
          This trip is outside the truck router's range, so the routes use general road data. Check
          bridge and truck restrictions.
        </p>
      )}
      {routes.length < 3 && (
        <p className="hint">Only {routes.length} distinct route(s) exist for this trip.</p>
      )}
      {routes.map((route) => (
        <RouteCard
          key={route.name}
          route={route}
          selected={route.name === selected}
          recommended={route.name === recommendation.route}
          onSelect={onSelect}
        />
      ))}
    </section>
  )
}

export default memo(RouteList)
