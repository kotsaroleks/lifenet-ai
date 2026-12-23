import L from "leaflet";
import { useEffect } from "react";
import { MapContainer, Marker, Polyline, TileLayer, useMap } from "react-leaflet";
import type { Candidate, Hospital } from "../api/types";
import { HospitalPin } from "./HospitalPin";

const DENVER_METRO_CENTER: [number, number] = [39.74, -104.99];
const DEFAULT_ZOOM = 10;

function FitBoundsOnData({ hospitals }: { hospitals: Hospital[] }) {
  const map = useMap();

  useEffect(() => {
    if (hospitals.length === 0) return;
    const bounds = L.latLngBounds(hospitals.map((h) => [h.lat, h.lon] as [number, number]));
    map.fitBounds(bounds, { padding: [30, 30] });
  }, [hospitals, map]);

  return null;
}

function originIcon(): L.DivIcon {
  return L.divIcon({
    className: "",
    html: `<div style="width:14px;height:14px;border-radius:2px;background:#38bdf8;border:2px solid white;transform:rotate(45deg);box-shadow:0 0 4px rgba(0,0,0,0.6);"></div>`,
    iconSize: [14, 14],
    iconAnchor: [7, 7],
  });
}

interface Props {
  hospitals: Hospital[];
  candidates?: Candidate[];
  recommendedFacilityId?: string | null;
  originLocation?: { lat: number; lon: number } | null;
  onHospitalClick?: (facilityId: string) => void;
}

export function NetworkMap({ hospitals, candidates, recommendedFacilityId, originLocation, onHospitalClick }: Props) {
  return (
    <MapContainer center={DENVER_METRO_CENTER} zoom={DEFAULT_ZOOM} className="h-full w-full">
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
      />
      <FitBoundsOnData hospitals={hospitals} />

      {hospitals.map((h) => (
        <HospitalPin
          key={h.facility_id}
          hospital={h}
          isRecommended={h.facility_id === recommendedFacilityId}
          onClick={onHospitalClick}
        />
      ))}

      {originLocation && <Marker position={[originLocation.lat, originLocation.lon]} icon={originIcon()} />}

      {candidates?.map((c) => {
        const isRecommended = c.facility_id === recommendedFacilityId;
        if (!originLocation) return null;
        const positions: [number, number][] =
          c.route_source === "osrm" && c.geometry
            ? c.geometry
            : [[originLocation.lat, originLocation.lon], [hospitals.find((h) => h.facility_id === c.facility_id)?.lat ?? 0, hospitals.find((h) => h.facility_id === c.facility_id)?.lon ?? 0]];
        return (
          <Polyline
            key={c.facility_id}
            positions={positions}
            pathOptions={{
              color: isRecommended ? "#38bdf8" : "#64748b",
              weight: isRecommended ? 5 : 2,
              dashArray: c.route_source === "haversine_fallback" ? "6 8" : undefined,
              opacity: isRecommended ? 0.9 : 0.5,
            }}
          />
        );
      })}
    </MapContainer>
  );
}
