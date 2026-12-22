import { useEffect, useId, useState } from 'react'
import { searchPlaces } from '../lib/api.js'

export default function PlaceInput({ label, placeholder, place, onChange }) {
  const id = useId()
  const [text, setText] = useState(place?.label ?? '')
  const [options, setOptions] = useState([])
  const [active, setActive] = useState(0)
  const [open, setOpen] = useState(false)
  const [message, setMessage] = useState('')

  useEffect(() => {
    const query = text.trim()
    if (place || query.length < 3) return
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const results = await searchPlaces(query, controller.signal)
        setOptions(results)
        setActive(0)
        setMessage(results.length ? '' : 'No places found')
      } catch (error) {
        if (error.name !== 'AbortError') setMessage(error.message)
      }
    }, 300)
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [text, place])

  function type(value) {
    setText(value)
    setOptions([])
    setMessage('')
    setOpen(true)
    if (place) onChange(null)
  }

  function choose(option) {
    setText(option.label)
    setOptions([])
    setOpen(false)
    onChange(option)
  }

  function handleKey(event) {
    if (!open || !options.length) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setActive((active + 1) % options.length)
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setActive((active - 1 + options.length) % options.length)
    } else if (event.key === 'Enter') {
      event.preventDefault()
      choose(options[active])
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  const expanded = open && options.length > 0

  return (
    <div className="field place">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        value={text}
        placeholder={placeholder}
        autoComplete="off"
        role="combobox"
        aria-expanded={expanded}
        aria-controls={`${id}-list`}
        aria-activedescendant={expanded ? `${id}-${active}` : undefined}
        onChange={(event) => type(event.target.value)}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKey}
      />
      {expanded && (
        <ul id={`${id}-list`} className="options" role="listbox">
          {options.map((option, index) => (
            <li
              key={option.label}
              id={`${id}-${index}`}
              role="option"
              aria-selected={index === active}
              onMouseEnter={() => setActive(index)}
              onMouseDown={(event) => {
                event.preventDefault()
                choose(option)
              }}
            >
              {option.label}
            </li>
          ))}
        </ul>
      )}
      {message && <p className="hint">{message}</p>}
    </div>
  )
}
