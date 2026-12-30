"use client";

import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { useTranslations } from "next-intl";
import { useEffect, useEffectEvent, useRef } from "react";
import { Button } from "@/components/ui/button";
import { type Point, roundPoint } from "./point";

// OpenStreetMap asks for this credit and allows light use only:
// https://operations.osmfoundation.org/policies/tiles/
const TILE_URL = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
const MAX_ZOOM = 19;
/** Cortaderas, in the middle of the corridor, and a zoom that shows both ends. */
const CORRIDOR_CENTER: L.LatLngTuple = [-32.5, -64.99];
const CORRIDOR_ZOOM = 11;
const POINT_ZOOM = 16;
const PIN_PIXELS = 24;

const pointAt = ({ lat, lng }: L.LatLng) => roundPoint({ latitude: lat, longitude: lng });

type Props = { point?: Point; onChange: (point: Point) => void };

/** A map to mark one point, by touch, by mouse or with the keyboard. */
export default function PointMap({ point, onChange }: Props) {
  const t = useTranslations("location");
  const box = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map>(null);
  const marker = useRef<L.Marker>(null);

  const mark = useEffectEvent((at: L.LatLng) => onChange(pointAt(at)));

  useEffect(() => {
    // The wheel keeps scrolling the page.
    const created = L.map(box.current!, { scrollWheelZoom: false });
    L.tileLayer(TILE_URL, { attribution: ATTRIBUTION, maxZoom: MAX_ZOOM }).addTo(created);
    created.setView(CORRIDOR_CENTER, CORRIDOR_ZOOM);
    created.on("click", (event) => mark(event.latlng));
    map.current = created;
    return () => {
      created.remove();
      map.current = null;
      marker.current = null;
    };
  }, []);

  const pinName = t("pin");
  useEffect(() => {
    if (!map.current) return;
    if (!point) {
      marker.current?.remove();
      marker.current = null;
      return;
    }
    const at = L.latLng(point.latitude, point.longitude);
    if (!marker.current) {
      const icon = L.divIcon({
        className: "rounded-full border-4 border-card bg-primary shadow-card",
        iconSize: [PIN_PIXELS, PIN_PIXELS],
      });
      const created = L.marker(at, { icon, draggable: true, title: pinName }).addTo(map.current);
      created.on("dragend", () => mark(created.getLatLng()));
      marker.current = created;
    }
    marker.current.setLatLng(at);
    // A point that is out of sight, or seen from far away, is brought up close.
    if (!map.current.getBounds().contains(at) || map.current.getZoom() === CORRIDOR_ZOOM) {
      map.current.setView(at, POINT_ZOOM);
    }
  }, [point, pinName]);

  return (
    <div className="flex w-full flex-col items-start gap-2">
      <p className="text-sm text-text-muted">{t("how")}</p>
      {/* Its own stacking, so that the map stays under the menus. */}
      <div
        ref={box}
        role="region"
        aria-label={t("map")}
        className="isolate aspect-square w-full rounded-md border border-control-border"
      />
      <Button
        variant="secondary"
        type="button"
        onClick={() => onChange(pointAt(map.current!.getCenter()))}
      >
        {t("useCentre")}
      </Button>
    </div>
  );
}
