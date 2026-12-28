import { useEffect, useRef, useState } from 'react'

/** Vrai dès que l'élément approche de l'écran, et le reste ensuite. */
export function useNear<T extends HTMLElement>(margin = 700) {
  const ref = useRef<T>(null)
  const [near, setNear] = useState(false)
  useEffect(() => {
    if (!ref.current || near) return
    const observer = new IntersectionObserver(
      (entries) => entries.some((entry) => entry.isIntersecting) && setNear(true),
      { rootMargin: `${margin}px 0px` },
    )
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [near, margin])
  return [ref, near] as const
}

/** Largeur réelle d'un élément, pour dessiner les graphiques à la bonne échelle. */
export function useWidth<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  const [width, setWidth] = useState(0)
  useEffect(() => {
    if (!ref.current) return
    const observer = new ResizeObserver(([entry]) =>
      setWidth(Math.round(entry?.contentRect.width ?? 0)),
    )
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [])
  return [ref, width] as const
}

/** Identifiant de la section affichée sous l'en-tête. */
export function useActiveSection(ids: readonly string[]): string | undefined {
  const [active, setActive] = useState<string>()
  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        const entry = entries.find((item) => item.isIntersecting)
        if (entry) setActive(entry.target.id)
      },
      { rootMargin: '-35% 0px -60% 0px' },
    )
    for (const id of ids) {
      const section = document.getElementById(id)
      if (section) observer.observe(section)
    }
    return () => observer.disconnect()
  }, [ids])
  return active
}

/**
 * Un graphique qui se charge pendant le défilement change la hauteur de la page, et le lien
 * n'arrive plus sur sa section. La cible est donc réalignée à l'arrivée, puis à chaque changement
 * de hauteur, jusqu'au premier geste du lecteur.
 */
export function useSteadyAnchors() {
  useEffect(() => {
    let target: Element | null = null
    let moving = false
    const align = () => {
      if (!target || moving) return
      const expected =
        Number.parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) +
        Number.parseFloat(getComputedStyle(target).scrollMarginTop)
      if (Math.abs(target.getBoundingClientRect().top - expected) > 2)
        target.scrollIntoView({ behavior: 'instant' })
    }
    const arrive = () => {
      moving = false
      align()
    }
    const release = () => {
      target = null
    }
    const follow = (event: MouseEvent) => {
      const link = (event.target as Element).closest('a[href^="#"]')
      if (!link) return
      target = document.getElementById(link.getAttribute('href')!.slice(1))
      moving = 'onscrollend' in window
    }
    const gestures = ['wheel', 'touchstart', 'pointerdown', 'keydown']
    const observer = new ResizeObserver(align)
    observer.observe(document.body)
    document.addEventListener('click', follow)
    window.addEventListener('scrollend', arrive)
    for (const name of gestures) window.addEventListener(name, release, { passive: true })
    return () => {
      observer.disconnect()
      document.removeEventListener('click', follow)
      window.removeEventListener('scrollend', arrive)
      for (const name of gestures) window.removeEventListener(name, release)
    }
  }, [])
}
