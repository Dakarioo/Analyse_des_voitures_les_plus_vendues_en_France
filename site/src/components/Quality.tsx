import { useState } from 'react'
import { type Check, engineering } from '../lib/content'
import { french } from '../lib/format'

const FAMILIES = ['Structure', 'Métier', 'Historique', 'Agrégats', 'Gold']
const checks = engineering.controles
const passed = (check: Check) => check.statut === 'Réussi'
/** Le pipeline note « Échoué » une alerte non satisfaite. Elle n'arrête rien : on l'appelle alerte. */
const outcome = (check: Check) => (passed(check) ? 'Réussi' : 'Alerte')

export function Quality() {
  const [code, setCode] = useState(checks.find((check) => !passed(check))!.code)
  const shown = checks.find((check) => check.code === code)!
  return (
    <div className="quality">
      <div className="quality-grid">
        {FAMILIES.map((family) => (
          <div key={family} role="group" aria-label={`Contrôles, ${family}`}>
            <p>{family}</p>
            <div>
              {checks
                .filter((check) => check.famille === family)
                .map((check) => (
                  <button
                    key={check.code}
                    type="button"
                    className={passed(check) ? undefined : 'is-alert'}
                    aria-pressed={check.code === code}
                    aria-label={`${check.code}, ${check.libelle} : ${outcome(check)}`}
                    onClick={() => setCode(check.code)}
                  >
                    {check.code}
                  </button>
                ))}
            </div>
          </div>
        ))}
      </div>
      <div className="quality-detail" aria-live="polite">
        <p>
          <b>{shown.code}</b> {french(shown.libelle)}
        </p>
        <dl>
          <div>
            <dt>Niveau</dt>
            <dd>{shown.niveau}</dd>
          </div>
          <div>
            <dt>Résultat</dt>
            <dd className={passed(shown) ? undefined : 'is-alert'}>{outcome(shown)}</dd>
          </div>
          <div>
            <dt>Mesure</dt>
            <dd>{french(shown.mesure)}</dd>
          </div>
        </dl>
      </div>
    </div>
  )
}
