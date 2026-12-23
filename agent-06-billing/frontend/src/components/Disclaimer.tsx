export function Disclaimer() {
  return (
    <footer className="border-t border-slate-800 bg-slate-950/80 px-4 py-3 text-center text-[11px] text-slate-500">
      Demo only — independent concept PoC, not affiliated with or endorsed by Stryker, CMS, or X12. Fee-schedule
      pricing uses real CY2026 Medicare rates for a single Colorado locality, but real agencies bill a
      Medicare/Medicaid/commercial payer mix at different, often non-public, rates — these numbers are
      illustrative, not a revenue projection. Denial-risk rules are heuristic, informed by real CARC categories,
      not trained on real historical denial data. This is a claim-ready summary, not a real X12 837 file. The
      closed-PCR input is either a real (but mileage-incomplete) fetch from Agent 02's live backend or a fully
      synthetic fixture — the source is always labeled below.
    </footer>
  );
}
