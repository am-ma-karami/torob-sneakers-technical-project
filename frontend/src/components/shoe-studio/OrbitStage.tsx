import { useEffect, useRef, useState, useLayoutEffect } from "react";
import type { createOrbit } from "./orbit";
import { mirrorShoeImage } from "../../lib/imageOrientation";
type Props = {
  model: string;
  next?: string;
  poster: string;
  name: string;
  angle: number;
  direction: number;
  onFailure: () => void;
  tilt?: { x: number; y: number };
};

export function OrbitStage({
  model,
  next,
  poster,
  name,
  angle,
  direction,
  onFailure,
  tilt,
}: Props) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const mirrored = mirrorShoeImage(poster);
  const [engine, setEngine] = useState<ReturnType<typeof createOrbit> | null>(
    null,
  );
  const [ready, setReady] = useState("");
  useEffect(() => {
    const surface = canvas.current;
    if (!surface) return;
    let mounted = true;
    let orbit: ReturnType<typeof createOrbit> | undefined;
    const lost = (event: Event) => {
      event.preventDefault();
      onFailure();
    };
    surface.addEventListener("webglcontextlost", lost);
    import("./orbit")
      .then(({ createOrbit }) => {
        if (!mounted) return;
        orbit = createOrbit(surface);
        setEngine(orbit);
      })
      .catch(() => {
        if (mounted) onFailure();
      });
    return () => {
      mounted = false;
      surface.removeEventListener("webglcontextlost", lost);
      orbit?.dispose();
    };
  }, [onFailure]);

  useEffect(() => {
    if (!engine) return;
    let current = true;
    engine
      .show(model, next, mirrored ? -direction : direction)
      .then(() => {
        if (current) setReady(model);
      })
      .catch(() => {
        if (current) onFailure();
      });
    return () => {
      current = false;
    };
  }, [engine, model, next, onFailure, direction, mirrored]);

  useLayoutEffect(() => {
    engine?.pose(
      mirrored ? -angle : angle,
      tilt?.x ?? 0,
      (mirrored ? -1 : 1) * (tilt?.y ?? 0),
    );
  }, [engine, angle, tilt?.x, tilt?.y, mirrored]);

  return (
    <div className="intro-orbit" data-ready={ready === model} data-has-model={Boolean(ready)}>
      <img
        src={poster}
        alt=""
        aria-hidden="true"
        data-shoe-mirrored={mirrored}
      />
      <canvas
        ref={canvas}
        role="img"
        aria-label={`نمای سه‌بعدی ${name}`}
        data-shoe-mirrored={mirrored}
      />
    </div>
  );
}
