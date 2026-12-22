import { useEffect, useRef, useState } from 'react'
import * as maplibregl from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import { formatDuration, formatMiles, formatTime } from '../lib/format.js'
import { createHeatmap } from '../lib/heatmap.js'
import { RISKS, riskColor } from '../lib/risk.js'
import { truckPosition } from '../lib/truck.js'

maplibregl.setWorkerUrl(workerUrl)

const STYLE_URL = 'https://tiles.openfreemap.org/styles/positron'
const EMPTY = { type: 'FeatureCollection', features: [] }

const forSelected = (name, yes, no) => ['case', ['==', ['get', 'route'], name ?? ''], yes, no]

function lineFeatures(routes) {
  return routes.flatMap((route) =>
    route.segments.map((segment) => ({
      type: 'Feature',
      properties: { route: route.name, risk: segment.risk },
      geometry: { type: 'LineString', coordinates: segment.coordinates },
    })),
  )
}

function checkpointFeatures(routes) {
  return routes.flatMap((route) =>
    route.checkpoints.map((point, index) => ({
      type: 'Feature',
      properties: { route: route.name, risk: point.risk, index },
      geometry: { type: 'Point', coordinates: [point.lon, point.lat] },
    })),
  )
}

function addLayers(map) {
  map.addSource('routes', { type: 'geojson', data: EMPTY })
  map.addSource('checkpoints', { type: 'geojson', data: EMPTY })
  const layout = { 'line-cap': 'round', 'line-join': 'round' }
  map.addLayer({ id: 'route-casing', type: 'line', source: 'routes', layout })
  map.addLayer({
    id: 'route-lines',
    type: 'line',
    source: 'routes',
    layout,
    paint: { 'line-color': riskColor },
  })
  map.addLayer({
    id: 'checkpoints',
    type: 'circle',
    source: 'checkpoints',
    paint: { 'circle-color': '#ffffff', 'circle-stroke-color': riskColor },
  })
}

function styleSelection(map, selected) {
  map.setPaintProperty('route-casing', 'line-color', forSelected(selected, '#1d2b36', '#ffffff'))
  map.setPaintProperty('route-casing', 'line-width', forSelected(selected, 9, 6))
  map.setPaintProperty('route-lines', 'line-width', forSelected(selected, 5, 3))
  map.setPaintProperty('checkpoints', 'circle-radius', forSelected(selected, 4.5, 2.5))
  map.setPaintProperty('checkpoints', 'circle-stroke-width', forSelected(selected, 2.5, 1.5))
  const order = forSelected(selected, 1, 0)
  map.setLayoutProperty('route-casing', 'line-sort-key', order)
  map.setLayoutProperty('route-lines', 'line-sort-key', order)
  map.setLayoutProperty('checkpoints', 'circle-sort-key', order)
}

function popupContent(route, point) {
  const box = document.createElement('div')
  const addLine = (text, tag = 'div') => {
    const line = document.createElement(tag)
    line.textContent = text
    box.append(line)
  }
  const { wind, gusts, rain, snow } = point.weather
  addLine(`Route ${route.name}, mile ${Math.round(point.mile)}`, 'strong')
  addLine(`ETA ${formatTime(point.eta)}`)
  addLine(`Risk: ${RISKS[point.risk].label}${point.causes.length ? ` (${point.causes.join(', ')})` : ''}`)
  addLine(`Wind ${Math.round(wind)} mph, gusts ${Math.round(gusts)} mph`)
  addLine(`Rain ${rain.toFixed(2)} in/hr, snow ${snow.toFixed(2)} in/hr`)
  return box
}

function labelPoint(route, index) {
  const { checkpoints } = route
  const point = checkpoints[Math.floor(((checkpoints.length - 1) * (index + 2)) / 6)]
  return [point.lon, point.lat]
}

export default function MapView({ trip, selected, heatmap, hour, layer, focus, onSelect }) {
  const container = useRef(null)
  const popup = useRef(null)
  const tripRef = useRef(trip)
  const [map, setMap] = useState(null)
  const [overlay, setOverlay] = useState(null)
  const [truck, setTruck] = useState(null)
  const route = trip?.routes.find((item) => item.name === selected)

  useEffect(() => {
    tripRef.current = trip
  }, [trip])

  useEffect(() => {
    const instance = new maplibregl.Map({
      container: container.current,
      style: STYLE_URL,
      center: [-97, 39],
      zoom: 3.6,
      dragRotate: false,
      pitchWithRotate: false,
    })
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right')
    popup.current = new maplibregl.Popup({ offset: 10 })

    const showCheckpoint = (event) => {
      const { route: name, index } = event.features[0].properties
      const target = tripRef.current.routes.find((item) => item.name === name)
      const point = target.checkpoints[index]
      popup.current
        .setLngLat([point.lon, point.lat])
        .setDOMContent(popupContent(target, point))
        .addTo(instance)
    }

    instance.on('load', () => {
      addLayers(instance)
      instance.on('click', 'checkpoints', showCheckpoint)
      instance.on('click', 'route-lines', (event) => {
        const box = [
          [event.point.x - 4, event.point.y - 4],
          [event.point.x + 4, event.point.y + 4],
        ]
        const onPoint = instance.queryRenderedFeatures(box, { layers: ['checkpoints'] }).length > 0
        if (!onPoint) onSelect(event.features[0].properties.route)
      })
      for (const id of ['checkpoints', 'route-lines']) {
        instance.on('mouseenter', id, () => (instance.getCanvas().style.cursor = 'pointer'))
        instance.on('mouseleave', id, () => (instance.getCanvas().style.cursor = ''))
      }
      setMap(instance)
    })
    return () => {
      setMap(null)
      instance.remove()
    }
  }, [onSelect])

  useEffect(() => {
    if (!map) return
    popup.current.remove()
    const routes = trip?.routes ?? []
    map.getSource('routes').setData({ type: 'FeatureCollection', features: lineFeatures(routes) })
    map
      .getSource('checkpoints')
      .setData({ type: 'FeatureCollection', features: checkpointFeatures(routes) })
    if (!routes.length) return

    const bounds = new maplibregl.LngLatBounds()
    routes.forEach((item) =>
      item.segments.forEach((segment) => segment.coordinates.forEach((c) => bounds.extend(c))),
    )
    map.fitBounds(bounds, { padding: { top: 60, bottom: 170, left: 50, right: 60 } })
  }, [map, trip])

  useEffect(() => {
    if (map) styleSelection(map, selected)
  }, [map, selected])

  useEffect(() => {
    if (!map || !trip) return
    const markers = trip.routes.map((item, index) => {
      const element = document.createElement('button')
      element.type = 'button'
      element.className = item.name === selected ? 'map-label selected' : 'map-label'
      element.textContent = `${item.name}  ${formatDuration(item.duration_seconds)}, ${formatMiles(item.distance_miles)}`
      element.style.borderColor = RISKS[item.worst_risk].color
      element.addEventListener('click', (event) => {
        event.stopPropagation()
        onSelect(item.name)
      })
      return new maplibregl.Marker({ element, anchor: 'bottom', offset: [0, -8] })
        .setLngLat(labelPoint(item, index))
        .addTo(map)
    })
    return () => markers.forEach((marker) => marker.remove())
  }, [map, trip, selected, onSelect])

  useEffect(() => {
    if (!map || !heatmap) return
    const created = createHeatmap(heatmap)
    created.draw(0, 'risk')
    map.addSource('heatmap', {
      type: 'canvas',
      canvas: created.canvas,
      coordinates: created.coordinates,
      animate: false,
    })
    map.addLayer(
      { id: 'heatmap', type: 'raster', source: 'heatmap', paint: { 'raster-fade-duration': 0 } },
      'route-casing',
    )
    setOverlay(created)
    return () => {
      setOverlay(null)
      if (map.style && map.getLayer('heatmap')) {
        map.removeLayer('heatmap')
        map.removeSource('heatmap')
      }
    }
  }, [map, heatmap])

  useEffect(() => {
    if (!overlay) return
    overlay.draw(hour, layer)
    const source = map.getSource('heatmap')
    source?.play()
    source?.pause()
  }, [map, overlay, hour, layer])

  useEffect(() => {
    if (!map || !route) return
    const element = document.createElement('div')
    element.className = 'truck'
    element.title = 'Truck position at the selected hour'
    const { lon, lat } = route.checkpoints[0]
    const marker = new maplibregl.Marker({ element }).setLngLat([lon, lat]).addTo(map)
    setTruck(marker)
    return () => marker.remove()
  }, [map, route])

  useEffect(() => {
    if (!truck || !route) return
    const start = Date.parse(route.checkpoints[0].eta)
    truck.setLngLat(truckPosition(route.checkpoints, start + hour * 3600000))
  }, [truck, route, hour])

  useEffect(() => {
    if (!map || !focus || !route) return
    const center = [focus.lon, focus.lat]
    map.easeTo({ center, zoom: Math.max(map.getZoom(), 7) })
    popup.current.setLngLat(center).setDOMContent(popupContent(route, focus)).addTo(map)
  }, [map, focus, route])

  return <div className="map" ref={container} />
}
