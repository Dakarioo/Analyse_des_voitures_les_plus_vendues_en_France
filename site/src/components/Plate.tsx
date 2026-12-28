/** Chiffre présenté comme une plaque : une immatriculation est l'unité de mesure de l'étude. */
export function Plate({
  children,
  band,
  size = 'small',
  tone,
}: {
  children: string
  band: string
  size?: 'large' | 'small'
  tone?: 'accent'
}) {
  return (
    <span className={`plate plate-${size}${tone ? ` plate-${tone}` : ''}`}>
      <span className="plate-band" aria-hidden>
        F
      </span>
      <span className="plate-text">{children}</span>
      <span className="plate-band">{band}</span>
    </span>
  )
}
