import L from "leaflet";
import { Marker, Popup } from "react-leaflet";
import type { Hospital } from "../api/types";

// Shared with the backend's NEAR_CAPACITY_THRESHOLD_PCT (85%) so pin color and
// the routing explain text never contradict each other.
const AMBER_THRESHOLD_PCT = 75;
const RED_THRESHOLD_PCT = 85;

function occupancyColor(pct: number): string {
  if (pct >= RED_THRESHOLD_PCT) return "#ef4444"; // red-500
  if (pct >= AMBER_THRESHOLD_PCT) return "#f59e0b"; // amber-500
  return "#22c55e"; // green-500
}

function buildDivIcon(color: string, isRecommended: boolean): L.DivIcon {
  const size = isRecommended ? 22 : 16;
  const border = isRecommended ? "3px solid #38bdf8" : "2px solid rgba(15,23,42,0.6)";
  return L.divIcon({
    className: "",
    html: `<div style="width:${size}px;height:${size}px;border-radius:9999px;background:${color};border:${border};box-shadow:0 0 4px rgba(0,0,0,0.5);"></div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
}

interface Props {
  hospital: Hospital;
  isRecommended?: boolean;
  onClick?: (facilityId: string) => void;
}

export function HospitalPin({ hospital, isRecommended = false, onClick }: Props) {
  const color = occupancyColor(hospital.simulated_capacity.ed_occupancy_pct);
  const icon = buildDivIcon(color, isRecommended);

  return (
    <Marker
      position={[hospital.lat, hospital.lon]}
      icon={icon}
      eventHandlers={onClick ? { click: () => onClick(hospital.facility_id) } : undefined}
    >
      <Popup>
        <div className="text-xs">
          <div className="font-semibold">{hospital.name}</div>
          <div>ED occupancy: {hospital.simulated_capacity.ed_occupancy_pct.toFixed(0)}%</div>
          <div>ICU beds available: {hospital.simulated_capacity.icu_beds_available}</div>
          <div>
            {hospital.capabilities.trauma_level ? `Level ${hospital.capabilities.trauma_level} Trauma` : "No trauma designation"}
            {" · "}
            {hospital.capabilities.stroke_center_level ? `${hospital.capabilities.stroke_center_level} Stroke Center` : "No stroke designation"}
            {" · "}
            {hospital.capabilities.cath_lab ? "Cath lab" : "No cath lab"}
          </div>
        </div>
      </Popup>
    </Marker>
  );
}
