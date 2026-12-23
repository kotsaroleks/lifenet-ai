export function Disclaimer() {
  return (
    <footer className="border-t border-slate-800 bg-slate-950/80 px-4 py-3 text-center text-[11px] text-slate-500">
      Demo only — independent concept PoC, not affiliated with or endorsed by Stryker, NHTSA, NEMSIS, or Synthea.
      Patient fixtures are hand-authored, Synthea-<em>format</em>-inspired, not real Synthea tool output. Case-mix
      weights for Cardiac/Trauma/Respiratory cite real 2024 NEMSIS national report percentages; Stroke's weight is
      a documented estimate (the report doesn't break it out separately). Protocol citations reference the real
      2021 NHTSA National EMS Education Standards document by section name. Branching decision-tree "correct
      path" logic is this engineer's own authoring against those standards and needs real EMS-educator review
      before any use. Cohort/trainee performance history is entirely simulated demo data. Personalization is
      simple rule-based logic, not an adaptive-learning model.
    </footer>
  );
}
