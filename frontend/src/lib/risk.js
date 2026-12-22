export const RISKS = [
  { label: 'Low', color: '#4c9f70' },
  { label: 'Moderate', color: '#e3b341' },
  { label: 'High', color: '#e07b39' },
  { label: 'Severe', color: '#c43d3d' },
  { label: 'No Travel', color: '#5f2167' },
]

export const riskColor = [
  'match',
  ['get', 'risk'],
  ...RISKS.slice(0, -1).flatMap((risk, index) => [index, risk.color]),
  RISKS.at(-1).color,
]
