import { useEffect, useRef } from "react";
import type { EcgRingBuffer } from "../hooks/useRunStream";
import { readOrderedSamples } from "../hooks/useRunStream";
import type { Scenario } from "../api/types";

/**
 * Only Lead II is a physiologically modeled signal (see backend/app/ecg_generator.py:
 * a sum-of-Gaussians P-QRS-T model, streamed as `ecg_lead_ii_mv`). Everything below
 * this line is a fixed, cosmetic gain/sign transform of that single real signal --
 * NOT an independently modeled 12-lead recording. It exists purely so the demo has a
 * familiar "12-lead" visual; V2-V4 gain is boosted for the STEMI scenario so the mini
 * grid visually echoes the alert's own "ST elevation V2-V4" explain text.
 */
const DERIVED_LEADS: { name: string; gain: number }[] = [
  { name: "I", gain: 0.6 },
  { name: "III", gain: 0.4 },
  { name: "aVR", gain: -0.5 },
  { name: "aVL", gain: 0.3 },
  { name: "aVF", gain: 0.9 },
  { name: "V1", gain: 0.5 },
  { name: "V2", gain: 0.7 },
  { name: "V3", gain: 0.9 },
  { name: "V4", gain: 1.0 },
  { name: "V5", gain: 0.8 },
  { name: "V6", gain: 0.65 },
];

const STEMI_BOOST_LEADS = new Set(["V2", "V3", "V4"]);
const STEMI_BOOST_FACTOR = 1.6;

interface Props {
  ecgBufferRef: React.MutableRefObject<EcgRingBuffer>;
  scenario: Scenario;
}

export function ECGTrace({ ecgBufferRef, scenario }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const miniCanvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    let raf: number;
    const draw = () => {
      drawLeadII(canvasRef.current);
      drawMiniGrid(miniCanvasRef.current, scenario);
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);

    function drawLeadII(canvas: HTMLCanvasElement | null) {
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      const { width, height } = canvas;
      drawGrid(ctx, width, height);
      drawTrace(ctx, readOrderedSamples(ecgBufferRef.current), width, height, 1.0, 60, "#4ade80");
    }

    function drawMiniGrid(canvas: HTMLCanvasElement | null, currentScenario: Scenario) {
      if (!canvas) return;
      const ctx = canvas.getContext("2d");
      if (!ctx) return;
      const { width, height } = canvas;
      ctx.fillStyle = "#000";
      ctx.fillRect(0, 0, width, height);

      const samples = readOrderedSamples(ecgBufferRef.current);
      const cols = 4;
      const rows = 3;
      const cellW = width / cols;
      const cellH = height / rows;

      DERIVED_LEADS.forEach((lead, idx) => {
        const col = idx % cols;
        const row = Math.floor(idx / cols);
        const x0 = col * cellW;
        const y0 = row * cellH;

        ctx.strokeStyle = "rgba(148,163,184,0.2)";
        ctx.strokeRect(x0, y0, cellW, cellH);
        ctx.fillStyle = "#94a3b8";
        ctx.font = "10px monospace";
        ctx.fillText(lead.name, x0 + 4, y0 + 12);

        const gain =
          currentScenario === "STEMI" && STEMI_BOOST_LEADS.has(lead.name)
            ? lead.gain * STEMI_BOOST_FACTOR
            : lead.gain;

        ctx.save();
        ctx.beginPath();
        ctx.rect(x0, y0, cellW, cellH);
        ctx.clip();
        ctx.translate(x0, y0 + cellH / 2);
        drawTrace(ctx, samples, cellW, cellH, gain, 30, "#38bdf8", true);
        ctx.restore();
      });
    }
  }, [ecgBufferRef, scenario]);

  return (
    <div className="space-y-3">
      <div className="rounded-lg border border-slate-800 bg-black p-2">
        <canvas ref={canvasRef} width={800} height={200} className="h-[200px] w-full" />
      </div>
      <div className="rounded-lg border border-slate-800 bg-black p-2">
        <canvas ref={miniCanvasRef} width={800} height={240} className="h-[240px] w-full" />
        <p className="mt-1 text-[10px] text-slate-500">
          Lead II is the only modeled signal; the other 11 traces are cosmetic derived views for demo framing.
        </p>
      </div>
    </div>
  );
}

function drawGrid(ctx: CanvasRenderingContext2D, width: number, height: number) {
  ctx.fillStyle = "#000";
  ctx.fillRect(0, 0, width, height);
  ctx.strokeStyle = "rgba(220,38,38,0.15)";
  ctx.lineWidth = 1;
  const step = 10;
  for (let x = 0; x < width; x += step) {
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, height);
    ctx.stroke();
  }
  for (let y = 0; y < height; y += step) {
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(width, y);
    ctx.stroke();
  }
}

function drawTrace(
  ctx: CanvasRenderingContext2D,
  samples: Float32Array,
  width: number,
  height: number,
  gain: number,
  mvToPx: number,
  color: string,
  centeredOnOrigin = false,
) {
  if (samples.length < 2) return;
  ctx.strokeStyle = color;
  ctx.lineWidth = centeredOnOrigin ? 1 : 1.5;
  ctx.beginPath();
  const midY = centeredOnOrigin ? 0 : height / 2;
  const pxPerSample = width / samples.length;
  for (let i = 0; i < samples.length; i++) {
    const x = i * pxPerSample;
    const y = midY - samples[i] * gain * mvToPx;
    if (i === 0) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();
}
