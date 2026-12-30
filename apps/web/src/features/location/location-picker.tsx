"use client";

import dynamic from "next/dynamic";
import { useTranslations } from "next-intl";
import { useState } from "react";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { type Point, roundPoint } from "./point";

// Loaded only for whoever asks for it (docs/plan/09-design-system.md).
const PointMap = dynamic(() => import("./point-map"), { ssr: false, loading: () => <Spinner /> });

const LOCATION_TIMEOUT_MS = 10_000;

/** The optional point of an address. It travels in the form as latitude and longitude. */
export function LocationPicker({ initial }: { initial?: Point }) {
  const t = useTranslations("location");
  const [point, setPoint] = useState(initial);
  const [open, setOpen] = useState(false);
  const [locating, setLocating] = useState(false);
  const [failed, setFailed] = useState(false);

  function locate() {
    setFailed(false);
    if (!navigator.geolocation) return setFailed(true);
    setLocating(true);
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => {
        setLocating(false);
        setPoint(roundPoint(coords));
        // To check it, and to correct it if the phone was off.
        setOpen(true);
      },
      () => {
        setLocating(false);
        setFailed(true);
      },
      { enableHighAccuracy: true, timeout: LOCATION_TIMEOUT_MS },
    );
  }

  function remove() {
    setPoint(undefined);
    setOpen(false);
  }

  return (
    <fieldset className="flex w-full flex-col items-start gap-2">
      <legend className="text-sm font-medium">{t("title")}</legend>
      <p className="text-sm text-text-muted">{t("why")}</p>
      {point && (
        <>
          <input type="hidden" name="latitude" value={point.latitude} />
          <input type="hidden" name="longitude" value={point.longitude} />
        </>
      )}
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" type="button" onClick={locate} loading={locating}>
          {t("useMine")}
        </Button>
        {!open && (
          <Button variant="secondary" type="button" onClick={() => setOpen(true)}>
            {point ? t("seeMap") : t("openMap")}
          </Button>
        )}
        {point && (
          <Button variant="ghost" type="button" onClick={remove}>
            {t("remove")}
          </Button>
        )}
      </div>
      <p aria-live="polite" className="font-semibold">
        {point ? t("marked") : ""}
      </p>
      {failed && <Alert variant="warning" title={t("failed")} />}
      {open && <PointMap point={point} onChange={setPoint} />}
    </fieldset>
  );
}
