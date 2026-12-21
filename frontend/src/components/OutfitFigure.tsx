import { keepPreviousData, queryOptions, useQuery } from '@tanstack/react-query';
import { useEffect, useMemo, useRef, useState, type CSSProperties } from 'react';
import { api, ApiError } from '../api';
import { dressingSteps, figurePieces, frameOf, garmentOnly, placeIn, svgSource, type FigurePieces } from '../figure';
import { queryKeys } from '../queryKeys';
import type { OutfitPieces } from '../today';
import type { WouldPiece } from '../wouldwork';
import { HangerIcon } from './Icons';

type Frame = [number, number, number, number];

/**
 * One drawing in the figure, placed in the outfit's own frame (null: it fills it). `step` is which layer it dresses
 * him in, from 0. `on` is the garment alone, coming down onto him; the others are the whole outfit up to that layer.
 */
interface Layer { src: string; place: CSSProperties | null; step: number; on?: boolean }

/** The figure as drawn: its layers, the outfit itself last, and the part of the plane it shows (when known). */
interface Drawn { layers: Layer[]; frame: Frame | null }

function lessMotion(): boolean {
  try {
    return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  } catch {
    return false;
  }
}

/** Ready to show, so a layer never appears late in the middle of the others. */
function decoded(src: string): Promise<void> {
  if (typeof Image === 'undefined') return Promise.resolve();
  const img = new Image();
  img.src = src;
  return typeof img.decode === 'function' ? img.decode().catch(() => undefined) : Promise.resolve();
}

/**
 * The outfit's drawings, a layer at a time: each step's own drawing, and before it, where a top goes on over another,
 * that garment alone. Only the outfit itself when one of the steps cannot be had (it is then shown at once, as it is
 * without the dressing). `steps` are the drawings of the layers under it, `svg` its own.
 */
function dressed(steps: (string | null)[], svg: string, whole: Frame, tops: number): Layer[] {
  const layers: Layer[] = [];
  for (const [step, drawing] of [...steps, svg].entries()) {
    const frame = drawing ? frameOf(drawing) : null;
    if (!drawing || !frame) return [];
    const place = drawing === svg ? null : placeIn(frame, whole);
    const garment = step > 0 && step < tops ? garmentOnly(drawing) : null;
    if (garment) layers.push({ src: svgSource(garment), place, step, on: true });
    layers.push({ src: svgSource(drawing), place, step });
  }
  return layers;
}

/** The outfit itself first, then (`layered`) the layers under it; each decoded, so a layer never appears late. */
async function draw(outfit: FigurePieces, layered: boolean): Promise<Drawn> {
  const svg = await api.outfitFigure(outfit);
  const frame = frameOf(svg);
  const under = layered && frame ? dressingSteps(outfit).slice(0, -1) : [];
  const drawings = await Promise.all(under.map((s) => api.outfitFigure(s).catch(() => null)));
  const tops = [outfit.base, outfit.mid, outfit.outer].filter(Boolean).length;
  let layers = frame && under.length ? dressed(drawings, svg, frame, tops) : [];
  if (!layers.length) layers = [{ src: svgSource(svg), place: null, step: 0 }];
  await Promise.all(layers.map((l) => decoded(l.src)));
  return { layers, frame };
}

/**
 * A figure is the same for as long as its pieces' drawings are (`version` is in its key), so once drawn it is kept and
 * never asked for again: switching to As worn and back, or coming back to the screen, shows it at once. A request on
 * its way is not called off when the figure leaves the screen, so its answer is kept for next time.
 */
export const figureQuery = (outfit: FigurePieces, version: string, layered: boolean) => queryOptions({
  queryKey: queryKeys.figure(outfit, version, layered),
  queryFn: () => draw(outfit, layered),
  staleTime: Infinity,
});

/** What is said in place of the figure when it cannot be drawn. */
export function figureError(e: unknown): string {
  return e instanceof ApiError && e.status === 0
    ? 'The drawing of the outfit needs Nines running on the computer. The pieces are still there.'
    : 'This outfit could not be drawn as worn. The pieces are still there.';
}

/** What is on the screen: a drawing, the one it takes the place of while it does, and whether he is dressed in it. */
interface Shown { now: Drawn; was: Drawn | null; dress: boolean }

/**
 * One outfit drawn as worn, front view, from the server. `version` changes when any piece's drawing does; the figure
 * drawn before stays on screen while the new one is drawn, and the new one then fades in over it, the two lined up, so
 * only the pieces that changed are seen to change. With `dress`, it is dressed a layer at a time once it is in sight
 * (each garment coming down onto him over the last), unless the device asks for less motion: Today keeps its outfits
 * side by side, and one is dressed when it is swiped to. `piece` is a piece not in the closet (a find, a piece being
 * checked), worn wherever a place names `CANDIDATE_ID` and drawn from its description.
 */
export function OutfitFigure({ pieces, version, alt, dress = false, piece = null }: {
  pieces: OutfitPieces; version: string; alt: string; dress?: boolean; piece?: WouldPiece | null;
}) {
  const outfit = useMemo(() => figurePieces(pieces, piece), [pieces, piece]);
  const asked = JSON.stringify([outfit, version]);
  const [first] = useState(asked);   // dressed once: a change to it afterwards is shown as a change
  const layered = dress && asked === first && !lessMotion();
  const figure = useQuery({ ...figureQuery(outfit, version, layered), placeholderData: keepPreviousData });
  const box = useRef<HTMLElement>(null);
  const [inSight, setInSight] = useState(() => typeof IntersectionObserver === 'undefined');
  useEffect(() => {
    const el = box.current;
    if (!dress || inSight || !el) return;
    const watch = new IntersectionObserver((seen) => {
      if (seen.some((e) => e.isIntersecting)) setInSight(true);
    }, { threshold: 0.5 });
    watch.observe(el);
    return () => watch.disconnect();
  }, [dress, inSight]);
  const [shown, setShown] = useState<Shown | null>(null);
  const ready = figure.data ?? null;
  if (ready && ready !== shown?.now) setShown({ now: ready, was: shown && !lessMotion() ? shown.now : null, dress: dress && !shown });
  return (
    <figure ref={box} className="today-figure" data-testid="outfit-figure" aria-busy={!ready || figure.isPlaceholderData}>
      {shown ? (
        <Drawing shown={shown} alt={alt} inSight={inSight} onChanged={() => setShown((s) => (s?.was ? { ...s, was: null } : s))} />
      ) : figure.error ? (
        <p className="muted today-figure-note">{figureError(figure.error)}</p>
      ) : (
        <span className="pic-placeholder" role="img" aria-label="Drawing the outfit"><HangerIcon /></span>
      )}
    </figure>
  );
}

/** The figure's pictures, one over the other in the outfit's frame, the outfit's own last. */
function Drawing({ shown: { now, was, dress }, alt, inSight, onChanged }: {
  shown: Shown; alt: string; inSight: boolean; onChanged: () => void;
}) {
  const outfit = now.layers[now.layers.length - 1];
  if (!now.frame) return <img src={outfit.src} alt={alt} />;
  const changing = Boolean(was?.frame);
  let layers = dress ? now.layers : [outfit];
  if (was?.frame) layers = [{ ...was.layers[was.layers.length - 1], place: placeIn(was.frame, now.frame) }, outfit];
  const ratio = (now.frame[2] / now.frame[3]).toFixed(4);
  // the drawing with a garment on takes over as that garment settles, before the next one comes
  const landed = (l: Layer) => !l.on && layers.some((o) => o.on && o.step === l.step);
  return (
    <span className={`figure-stack ${changing ? 'is-changing' : dress ? 'is-dressing' : ''}${inSight ? ' is-in-sight' : ''}`}
      style={{ aspectRatio: ratio, width: `min(100%, calc(var(--figure-h) * ${ratio}))` }}>
      {layers.map((l) => (
        <img key={l.src} src={l.src} alt={l === outfit ? alt : ''} aria-hidden={l === outfit ? undefined : true}
          className={changing ? undefined : l.on ? 'is-going-on' : landed(l) ? 'is-on' : undefined}
          style={{ ...l.place, animationDelay: changing ? undefined : `calc(${l.step} * var(--dur-move) + ${landed(l) ? 1 : 0} * var(--dur-quick))` }}
          onAnimationEnd={changing && l === outfit ? onChanged : undefined} />
      ))}
    </span>
  );
}
