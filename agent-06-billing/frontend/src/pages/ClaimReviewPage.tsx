import { useClaim } from "../hooks/useClaim";
import { ClaimLoader } from "../components/ClaimLoader";
import { LineItemTable } from "../components/LineItemTable";
import { DenialRiskBanner } from "../components/DenialRiskBanner";
import { PcrSourceNote } from "../components/PcrSourceNote";
import { ClaimReviewActions } from "../components/ClaimReviewActions";

export function ClaimReviewPage() {
  const { claim, loading, error, loadClaim, approve, hold } = useClaim();

  return (
    <div className="mx-auto max-w-3xl space-y-6 p-6">
      <div>
        <h1 className="text-xl font-semibold">Claim Review</h1>
        <p className="text-sm text-slate-400">Extract, price, and review a claim from a closed PCR.</p>
      </div>

      <ClaimLoader loading={loading} onSubmit={loadClaim} />
      {error && <p className="text-sm text-red-400">{error}</p>}

      {claim && (
        <>
          <PcrSourceNote claim={claim} />
          <LineItemTable lineItems={claim.line_items} totalAllowedUsd={claim.total_allowed_usd} />

          {claim.denial_risk_flags.length > 0 && (
            <div className="space-y-2">
              <h2 className="text-sm font-semibold text-slate-200">Denial Risk Flags</h2>
              {claim.denial_risk_flags.map((flag, i) => (
                <DenialRiskBanner key={i} flag={flag} />
              ))}
            </div>
          )}

          <ClaimReviewActions claim={claim} onApprove={approve} onHold={hold} />
        </>
      )}
    </div>
  );
}
