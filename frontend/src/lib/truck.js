export function truckPosition(checkpoints, timestamp) {
  const last = checkpoints.at(-1)
  if (timestamp >= Date.parse(last.eta)) return [last.lon, last.lat]
  const index = checkpoints.findIndex((point) => Date.parse(point.eta) > timestamp)
  if (index < 1) return [checkpoints[0].lon, checkpoints[0].lat]
  const from = checkpoints[index - 1]
  const to = checkpoints[index]
  const start = Date.parse(from.eta)
  const ratio = (timestamp - start) / (Date.parse(to.eta) - start)
  return [from.lon + (to.lon - from.lon) * ratio, from.lat + (to.lat - from.lat) * ratio]
}
