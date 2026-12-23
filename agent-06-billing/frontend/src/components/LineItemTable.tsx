import type { LineItem } from "../api/types";

interface Props {
  lineItems: LineItem[];
  totalAllowedUsd: number;
}

export function LineItemTable({ lineItems, totalAllowedUsd }: Props) {
  return (
    <div className="overflow-hidden rounded-lg border border-slate-800">
      <table className="w-full text-sm">
        <thead className="bg-slate-900 text-xs uppercase text-slate-400">
          <tr>
            <th className="px-3 py-2 text-left">HCPCS</th>
            <th className="px-3 py-2 text-left">Description</th>
            <th className="px-3 py-2 text-right">Qty</th>
            <th className="px-3 py-2 text-right">Allowed Amount</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-800 bg-slate-900/50">
          {lineItems.map((item) => (
            <tr key={item.hcpcs_code}>
              <td className="px-3 py-2 font-mono text-slate-300">{item.hcpcs_code}</td>
              <td className="px-3 py-2 text-slate-300">
                {item.description}
                {item.mileage_source === "estimated" && (
                  <span className="ml-2 text-[10px] italic text-amber-400">estimated mileage</span>
                )}
              </td>
              <td className="px-3 py-2 text-right text-slate-400">{item.quantity ?? "—"}</td>
              <td className="px-3 py-2 text-right text-slate-200">${item.allowed_amount_usd.toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t border-slate-700 bg-slate-900 font-semibold">
            <td className="px-3 py-2" colSpan={3}>
              Total Allowed
            </td>
            <td className="px-3 py-2 text-right text-slate-100">${totalAllowedUsd.toFixed(2)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
