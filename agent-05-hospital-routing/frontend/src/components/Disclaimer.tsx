export function Disclaimer() {
  return (
    <footer className="border-t border-slate-800 bg-slate-950/80 px-4 py-3 text-center text-[11px] text-slate-500">
      Demo only — independent concept PoC, not affiliated with or endorsed by Stryker, CMS, CDPHE, or
      OpenStreetMap. Hospital names, addresses, and CMS ratings are real (CMS Hospital General Information);
      geolocation is real (one-time Nominatim geocoding); drive times use real road-network routing (OSRM's
      public demo server, best-effort with a documented fallback). Stroke/trauma/cath-lab designations are
      hand-curated for this demo region from general public knowledge, not a live verified registry. The
      "live" ED capacity feed is fully synthetic, not calibrated against real historical data. Routing
      recommendations are illustrative only, not a clinical or EMTALA-compliance decision tool.
    </footer>
  );
}
