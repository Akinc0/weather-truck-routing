import { RISKS } from './risk.js'

const MAX_SIZE = 480
const OPACITY = 175
const LEVELS = RISKS.length

const mercatorY = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360))
const latitude = (y) => (Math.atan(Math.exp(y)) * 360) / Math.PI - 90

export function severity(value, limits) {
  let lower = 0
  for (let i = 0; i < limits.length; i++) {
    if (value < limits[i]) return i + (value - lower) / (limits[i] - lower)
    lower = limits[i]
  }
  return LEVELS - 0.01
}

function createPalette() {
  const size = 256
  const colors = RISKS.map(({ color }) =>
    [1, 3, 5].map((start) => parseInt(color.slice(start, start + 2), 16)),
  )
  const palette = new Uint8ClampedArray(size * 3)
  for (let i = 0; i < size; i++) {
    const position = Math.min(LEVELS - 1, Math.max(0, (i / size) * LEVELS - 0.5))
    const index = Math.min(LEVELS - 2, Math.floor(position))
    const ratio = position - index
    for (let c = 0; c < 3; c++) {
      palette[i * 3 + c] = colors[index][c] * (1 - ratio) + colors[index + 1][c] * ratio
    }
  }
  return palette
}

const palette = createPalette()

export function createHeatmap(grid) {
  const { south, west, step, rows, cols, cells, limits } = grid
  const bounds = {
    south: south - step,
    north: south + rows * step,
    west: west - step,
    east: west + cols * step,
  }
  const top = mercatorY(bounds.north)
  const bottom = mercatorY(bounds.south)
  const mapWidth = ((bounds.east - bounds.west) * Math.PI) / 180
  const scale = MAX_SIZE / Math.max(mapWidth, top - bottom)
  const width = Math.max(1, Math.round(mapWidth * scale))
  const height = Math.max(1, Math.round((top - bottom) * scale))

  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext('2d')
  const image = context.createImageData(width, height)

  const lookup = new Map(cells.map((cell, index) => [cell.row * cols + cell.col, index]))
  const findCell = (row, col) =>
    row < 0 || col < 0 || row >= rows || col >= cols ? undefined : lookup.get(row * cols + col)

  const pixels = []
  const neighbours = []
  const weights = []
  for (let y = 0; y < height; y++) {
    const lat = latitude(top - ((y + 0.5) / height) * (top - bottom))
    const row = (lat - south) / step
    const row0 = Math.floor(row)
    for (let x = 0; x < width; x++) {
      const col = ((x + 0.5) / width) * (cols + 1) - 1
      const col0 = Math.floor(col)
      const corners = [
        [findCell(row0, col0), (1 - row + row0) * (1 - col + col0)],
        [findCell(row0, col0 + 1), (1 - row + row0) * (col - col0)],
        [findCell(row0 + 1, col0), (row - row0) * (1 - col + col0)],
        [findCell(row0 + 1, col0 + 1), (row - row0) * (col - col0)],
      ]
      const total = corners.reduce((sum, [cell, w]) => (cell === undefined ? sum : sum + w), 0)
      if (total < 0.01) continue
      const pixel = y * width + x
      pixels.push(pixel)
      for (const [cell, weight] of corners) {
        neighbours.push(cell ?? 0)
        weights.push(cell === undefined ? 0 : weight / total)
      }
      image.data[pixel * 4 + 3] = OPACITY * Math.min(1, total * 1.4)
    }
  }
  const pixelIndex = Uint32Array.from(pixels)
  const cellIndex = Uint16Array.from(neighbours)
  const cellWeight = Float32Array.from(weights)

  const scores = {}
  for (const layer of ['wind', 'rain', 'snow']) {
    scores[layer] = cells.map((cell) => cell[layer].map((value) => severity(value, limits[layer])))
  }
  scores.risk = cells.map((_, i) =>
    scores.wind[i].map((wind, hour) => Math.max(wind, scores.rain[i][hour], scores.snow[i][hour])),
  )
  const current = new Float32Array(cells.length)

  function draw(hour, layer) {
    const before = Math.floor(hour)
    const ratio = hour - before
    scores[layer].forEach((series, i) => {
      const next = series[Math.min(before + 1, series.length - 1)]
      current[i] = series[before] * (1 - ratio) + next * ratio
    })
    for (let i = 0; i < pixelIndex.length; i++) {
      const n = i * 4
      const score =
        current[cellIndex[n]] * cellWeight[n] +
        current[cellIndex[n + 1]] * cellWeight[n + 1] +
        current[cellIndex[n + 2]] * cellWeight[n + 2] +
        current[cellIndex[n + 3]] * cellWeight[n + 3]
      const color = Math.min(255, Math.floor((score / LEVELS) * 256)) * 3
      const target = pixelIndex[i] * 4
      image.data[target] = palette[color]
      image.data[target + 1] = palette[color + 1]
      image.data[target + 2] = palette[color + 2]
    }
    context.putImageData(image, 0, 0)
  }

  const coordinates = [
    [bounds.west, bounds.north],
    [bounds.east, bounds.north],
    [bounds.east, bounds.south],
    [bounds.west, bounds.south],
  ]
  return { canvas, coordinates, draw }
}
