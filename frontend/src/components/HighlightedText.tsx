import type { TopToken } from "../types";

interface HighlightedTextProps {
  text: string;
  tokens: TopToken[];
}

/** Wraps influential tokens in <mark>. Uses React nodes only (no innerHTML), so text is always escaped. */
export function HighlightedText({ text, tokens }: HighlightedTextProps) {
  if (tokens.length === 0 || !text) return null;
  const directions = new Map(tokens.map((t) => [t.token.toLowerCase(), t.direction]));
  const parts = text.split(/([A-Za-z']+)/);

  return (
    <div className="highlighted" aria-label="Analyzed text with influential tokens highlighted">
      {parts.map((part, i) => {
        const direction = directions.get(part.toLowerCase());
        return direction ? (
          <mark key={i} className={direction}>
            {part}
          </mark>
        ) : (
          <span key={i}>{part}</span>
        );
      })}
    </div>
  );
}
