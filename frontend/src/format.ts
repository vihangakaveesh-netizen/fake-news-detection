export function pct(value: number, digits = 1): string {
  return (Number(value) * 100).toFixed(digits);
}

export function errorText(err: unknown): string {
  return err instanceof Error ? err.message : "Something went wrong";
}
