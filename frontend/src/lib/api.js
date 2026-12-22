async function request(url, options) {
  let response
  try {
    response = await fetch(url, options)
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('Could not reach the server. Check your connection and try again.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) throw new Error(errorMessage(data))
  return data
}

function errorMessage(data) {
  if (!data) return 'Something went wrong. Please try again.'
  if (typeof data === 'string') return data
  const first = Array.isArray(data) ? data[0] : data.detail || Object.values(data)[0]
  return errorMessage(first)
}

function post(url, body, signal) {
  return request(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
}

export const searchPlaces = (query, signal) =>
  request(`/api/places/?q=${encodeURIComponent(query)}`, { signal })

export const planTrip = (trip, signal) => post('/api/plan/', trip, signal)

export const loadHeatmap = (body, signal) => post('/api/heatmap/', body, signal)
