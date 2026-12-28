import engineering from '../data/etl.json'
import intelligence from '../data/powerbi.json'
import summary from '../data/resume.json'

export { engineering, intelligence, summary }

export type Check = (typeof engineering.controles)[number]
