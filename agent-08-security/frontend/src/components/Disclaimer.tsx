export function Disclaimer() {
  return (
    <footer className="border-t border-slate-800 bg-slate-950/80 px-4 py-3 text-center text-[11px] text-slate-500">
      Demo only — independent concept PoC, not affiliated with or endorsed by Stryker, the Canadian Institute for
      Cybersecurity (UNB), or HHS. The anomaly classifier is a real RandomForest trained on the real NSL-KDD
      intrusion-detection benchmark (substituted for the spec's originally-named, registration-gated CICIDS2017),
      with real held-out accuracy figures documented in the README, not invented. The Gateway/Server topology is
      entirely simulated — illustrative of LIFENET's <em>publicly described</em> architecture shape, not real
      infrastructure. Injected demo attacks are pre-selected real high-confidence NSL-KDD rows timed for
      presentation reliability, not randomly-occurring. NSL-KDD reflects a well-validated modeling-technique
      benchmark from an older era, not a current threat-intelligence feed. HHS breach statistics shown are real
      and current but used only for narrative context, not model training. No real LIFENET integration, no real
      intrusion-response actions, no compliance certification claims.
    </footer>
  );
}
