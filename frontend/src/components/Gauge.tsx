import { pct } from "../format";

interface GaugeProps {
  probReal: number;
  probFake: number;
}

export function Gauge({ probReal, probFake }: GaugeProps) {
  const label = `Real ${pct(probReal)} percent, fake ${pct(probFake)} percent`;
  return (
    <div>
      <div className="gauge" role="img" aria-label={label}>
        <div className="gauge-real" style={{ width: `${pct(probReal)}%` }} />
        <div className="gauge-fake" style={{ width: `${pct(probFake)}%` }} />
      </div>
      <div className="gauge-labels">
        <span className="text-real">Real {pct(probReal)}%</span>
        <span className="text-fake">Fake {pct(probFake)}%</span>
      </div>
    </div>
  );
}
