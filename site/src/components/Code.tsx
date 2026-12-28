import type { ReactNode } from 'react'

const PATTERNS = {
  python:
    /(?<comment>#.*$|"""[\s\S]*?""")|(?<string>f?"[^"\n]*"|'[^'\n]*')|(?<word>\b(?:def|class|return|if|for|in|with|as|raise|from|not|and|or|None|True|False|else|lambda)\b)/gm,
  dax: /(?<comment>\/\/.*$)|(?<string>"[^"\n]*")|(?<measure>(?<![\w\]])\[[^\]]+\])|(?<word>\b(?:VAR|RETURN|IF|NOT|ISBLANK|CALCULATE|CALCULATETABLE|DIVIDE|RANKX|FILTER|ALL|REMOVEFILTERS|KEEPFILTERS|SAMEPERIODLASTYEAR|DATESYTD|TREATAS|SELECTEDVALUE|HASONEVALUE|EOMONTH|MAX|VALUES|FALSE|DESC|SKIP)\b)/gm,
}

/** Coloration légère : commentaires, textes, mots du langage. Le code vient des fichiers réels. */
function highlight(code: string, language: keyof typeof PATTERNS): ReactNode[] {
  const parts: ReactNode[] = []
  let position = 0
  for (const match of code.matchAll(PATTERNS[language])) {
    const kind = Object.entries(match.groups ?? {}).find(([, value]) => value !== undefined)?.[0]
    parts.push(code.slice(position, match.index))
    parts.push(
      <span key={match.index} className={`code-${kind}`}>
        {match[0]}
      </span>,
    )
    position = match.index + match[0].length
  }
  parts.push(code.slice(position))
  return parts
}

export function Code({
  code,
  language,
  label,
}: {
  code: string
  language: keyof typeof PATTERNS
  label: string
}) {
  return (
    // Un long extrait défile : il doit rester accessible au clavier.
    // oxlint-disable-next-line jsx-a11y/no-noninteractive-tabindex
    <pre className="code" tabIndex={0} role="region" aria-label={label}>
      <code>{highlight(code, language)}</code>
    </pre>
  )
}
