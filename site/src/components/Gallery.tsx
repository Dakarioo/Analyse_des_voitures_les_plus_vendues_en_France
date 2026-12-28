import { ChevronLeft, ChevronRight, Maximize2, X } from 'lucide-react'
import { type KeyboardEvent, useRef, useState } from 'react'

const BASE = `${import.meta.env.BASE_URL}captures/`
const PAGES = [
  {
    file: '01_vue_ensemble',
    title: "Vue d'ensemble",
    question: 'Où en est le marché français des voitures neuves ?',
    text: 'Cinq indicateurs, la courbe annuelle, les motorisations, les premières marques et la comparaison mensuelle de 2026 avec 2025.',
  },
  {
    file: '02_modeles_constructeurs',
    title: 'Modèles et constructeurs',
    question: 'Quels modèles et quelles marques dominent ?',
    text: 'Classements filtrables par année, énergie et marque, et comparaison de deux modèles au choix.',
  },
  {
    file: '03_evolution_historique',
    title: 'Évolution historique',
    question: 'Comment le marché a-t-il changé depuis 2011 ?',
    text: 'Années de rupture, parts des marques, rang annuel de dix modèles, avant et après 2020.',
  },
  {
    file: '04_motorisations_territoires',
    title: 'Motorisations et territoires',
    question: "Où et chez qui l'électrique progresse-t-il ?",
    text: "Carte et classement des départements, motorisations par région, part de l'électrique selon l'acheteur.",
  },
  {
    file: '05_methode_limites',
    title: 'Méthode et limites',
    question: 'Que mesurent ces chiffres ?',
    text: 'Réserves de lecture, sources, écart entre les deux producteurs et résultat des contrôles de qualité.',
  },
] as const

/** Captures du rapport : une vue choisie dans la liste, agrandie dans une fenêtre. */
export function Gallery() {
  const [index, setIndex] = useState(0)
  const dialog = useRef<HTMLDialogElement>(null)
  const page = PAGES[index]!
  const counter = `0${index + 1} / 0${PAGES.length}`
  const go = (step: number) => setIndex((index + step + PAGES.length) % PAGES.length)
  const press = (event: KeyboardEvent) => {
    if (event.key === 'ArrowRight') go(1)
    if (event.key === 'ArrowLeft') go(-1)
  }

  return (
    <div className="gallery">
      <figure>
        <button type="button" className="gallery-open" onClick={() => dialog.current?.showModal()}>
          <span className="gallery-caption">
            <span>Power BI</span>
            <b>{counter}</b>
            <span className="gallery-action">
              <Maximize2 aria-hidden size={16} /> Agrandir
            </span>
          </span>
          <img
            key={page.file}
            src={`${BASE}${page.file}-860.webp`}
            srcSet={`${BASE}${page.file}-860.webp 860w, ${BASE}${page.file}.webp 1443w`}
            sizes="(min-width: 1000px) 780px, 92vw"
            width={1443}
            height={810}
            loading="lazy"
            decoding="async"
            alt={`la page « ${page.title} » du rapport`}
          />
        </button>
        <figcaption className="gallery-text" aria-live="polite">
          {page.text}
        </figcaption>
      </figure>
      <ol>
        {PAGES.map((item, i) => (
          <li key={item.file}>
            <button type="button" aria-pressed={i === index} onClick={() => setIndex(i)}>
              <b>{item.title}</b>
              <span>{item.question}</span>
            </button>
          </li>
        ))}
      </ol>

      {/* La fenêtre reçoit les flèches gauche et droite ; Échap la ferme. */}
      {/* oxlint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
      <dialog ref={dialog} aria-label="Captures du rapport Power BI" onKeyDown={press}>
        <div className="viewer">
          <div className="viewer-bar">
            <p>
              <b>{page.title}</b> {index + 1} sur {PAGES.length}
            </p>
            <button type="button" onClick={() => go(-1)} aria-label="Capture précédente">
              <ChevronLeft aria-hidden />
            </button>
            <button type="button" onClick={() => go(1)} aria-label="Capture suivante">
              <ChevronRight aria-hidden />
            </button>
            <button type="button" onClick={() => dialog.current?.close()} aria-label="Fermer">
              <X aria-hidden />
            </button>
          </div>
          {/* oxlint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
          <div className="viewer-image" tabIndex={0} role="region" aria-label="Capture agrandie">
            <img
              src={`${BASE}${page.file}.webp`}
              width={1443}
              height={810}
              loading="lazy"
              alt={`Page « ${page.title} » du rapport Power BI, en taille réelle`}
            />
          </div>
          <p className="viewer-text">
            {page.question} {page.text}
          </p>
        </div>
      </dialog>
    </div>
  )
}
