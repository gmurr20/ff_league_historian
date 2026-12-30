import { ref, computed, watch, onMounted, onUnmounted, type Ref, type ComputedRef } from 'vue';
import { select } from 'd3-selection';
import { zoom, zoomIdentity, type ZoomBehavior, type D3ZoomEvent } from 'd3-zoom';
import { drag, type D3DragEvent } from 'd3-drag';
import 'd3-transition';

export interface GraphBounds {
  minX: number;
  minY: number;
  maxX: number;
  maxY: number;
  width: number;
  height: number;
}

export interface CanvasTransform {
  x: number;
  y: number;
  k: number;
}

export interface UseDiagramCanvasOptions {
  svgRef: Ref<SVGSVGElement | null>;
  bounds: ComputedRef<GraphBounds>;
  preserveOnHeightResize?: ComputedRef<boolean>;
  getNodePosition: (nodeId: number) => { x: number; y: number } | undefined;
  onNodeMove: (nodeId: number, x: number, y: number) => void;
  onNodeClick: (nodeId: number) => void;
  onBackgroundClick?: () => void;
  onUserInteract?: () => void;
  minScale?: number;
  maxScale?: number;
  dragThresholdPx?: number;
}

interface PointerCoords {
  x: number;
  y: number;
}

function getSourcePointer(sourceEvent: unknown): PointerCoords | null {
  if (!sourceEvent || typeof sourceEvent !== 'object') return null;
  const ev = sourceEvent as Partial<MouseEvent & TouchEvent>;
  const touch = ev.touches?.[0] ?? ev.changedTouches?.[0];
  if (touch) return { x: touch.clientX, y: touch.clientY };
  if (typeof ev.clientX === 'number' && typeof ev.clientY === 'number') {
    return { x: ev.clientX, y: ev.clientY };
  }
  return null;
}

export function useDiagramCanvas(options: UseDiagramCanvasOptions) {
  const minScale = options.minScale ?? 0.35;
  const maxScale = options.maxScale ?? 3.0;
  const dragThresholdPx = options.dragThresholdPx ?? 6;

  const transform = ref<CanvasTransform>({ x: 0, y: 0, k: 1 });
  const zoomPercent = computed(() => Math.round(transform.value.k * 100));
  const draggingNodeId = ref<number | null>(null);
  const isPanning = ref(false);

  let zoomBehavior: ZoomBehavior<SVGSVGElement, unknown> | null = null;
  let resizeObserver: ResizeObserver | null = null;
  let lastViewportSize = { width: 0, height: 0 };
  let panStart: PointerCoords | null = null;
  let didPan = false;
  let suppressClickUntil = 0;

  const boundNodeEls = new Map<number, SVGGElement>();

  function setupZoom(svgEl: SVGSVGElement) {
    zoomBehavior = zoom<SVGSVGElement, unknown>()
      .scaleExtent([minScale, maxScale])
      .filter((event: Event) => {
        if (event.type === 'wheel') return true;
        if ('touches' in event && (event as TouchEvent).touches.length >= 2) return true;
        if ('button' in event && (event as MouseEvent).button !== 0) return false;
        return !(event.target as Element | null)?.closest?.('[data-node-id]');
      })
      .on('start', (event: D3ZoomEvent<SVGSVGElement, unknown>) => {
        if (event.sourceEvent) {
          options.onUserInteract?.();
          if (event.sourceEvent.type !== 'wheel') {
            isPanning.value = true;
            panStart = getSourcePointer(event.sourceEvent);
            didPan = false;
          }
        }
      })
      .on('zoom', (event: D3ZoomEvent<SVGSVGElement, unknown>) => {
        transform.value = { x: event.transform.x, y: event.transform.y, k: event.transform.k };
        if (panStart && event.sourceEvent) {
          const cur = getSourcePointer(event.sourceEvent);
          if (cur && Math.hypot(cur.x - panStart.x, cur.y - panStart.y) >= dragThresholdPx) {
            didPan = true;
          }
        }
      })
      .on('end', (event: D3ZoomEvent<SVGSVGElement, unknown>) => {
        const src = event.sourceEvent as Event | null;
        const target = src?.target as Element | null;
        if (didPan) suppressClickUntil = Date.now() + 120;
        if (
          src &&
          src.type !== 'wheel' &&
          !didPan &&
          options.onBackgroundClick &&
          !target?.closest?.('[data-node-id]') &&
          !target?.closest?.('[data-edge-key]')
        ) {
          options.onBackgroundClick();
        }
        isPanning.value = false;
        panStart = null;
        didPan = false;
      });

    select<SVGSVGElement, unknown>(svgEl).call(zoomBehavior).on('dblclick.zoom', null);
  }

  /**
   * Asymmetric HUD-safe framing: reserves space for the top-right zoom/fullscreen
   * HUD and bottom-right dock so nodes and nameplates never sit beneath controls.
   */
  function fitToView(animate = true) {
    const svgEl = options.svgRef.value;
    if (!svgEl || !zoomBehavior) return;
    const width = svgEl.clientWidth;
    const height = svgEl.clientHeight;
    if (width <= 0 || height <= 0) return;

    const b = options.bounds.value;
    const padX = width < 520 ? 16 : 28;
    const padTop = 58;
    const padBottom = 60;

    const availW = Math.max(width - padX * 2, 100);
    const availH = Math.max(height - padTop - padBottom, 100);
    const scale = Math.max(
      minScale,
      Math.min(1.25, Math.min(availW / Math.max(b.width, 160), availH / Math.max(b.height, 140)))
    );

    const centerX = width / 2;
    const centerY = padTop + availH / 2;
    const tx = centerX - (b.minX + b.width / 2) * scale;
    const ty = centerY - (b.minY + b.height / 2) * scale;
    const next = zoomIdentity.translate(tx, ty).scale(scale);
    const sel = select<SVGSVGElement, unknown>(svgEl);

    if (animate) sel.transition().duration(260).call(zoomBehavior.transform, next);
    else sel.call(zoomBehavior.transform, next);
  }

  function zoomBy(factor: number) {
    if (!options.svgRef.value || !zoomBehavior) return;
    options.onUserInteract?.();
    select<SVGSVGElement, unknown>(options.svgRef.value)
      .transition()
      .duration(180)
      .call(zoomBehavior.scaleBy, factor);
  }

  function bindNodeDrag(nodeId: number, el: SVGGElement | null) {
    const existing = boundNodeEls.get(nodeId);
    if (existing && existing !== el) {
      select(existing).on('.drag', null);
      boundNodeEls.delete(nodeId);
    }
    if (!el || existing === el) return;
    boundNodeEls.set(nodeId, el);

    let startPointer: PointerCoords | null = null;
    let startWorld = { x: 0, y: 0 };
    let moved = false;

    const behavior = drag<SVGGElement, unknown>()
      .filter((event: Event) => {
        if ('touches' in event && (event as TouchEvent).touches.length >= 2) return false;
        return !('button' in event) || (event as MouseEvent).button === 0;
      })
      .on('start', (event: D3DragEvent<SVGGElement, unknown, unknown>) => {
        const pos = options.getNodePosition(nodeId);
        startWorld = pos ? { ...pos } : { x: 0, y: 0 };
        startPointer = getSourcePointer(event.sourceEvent);
        moved = false;
      })
      .on('drag', (event: D3DragEvent<SVGGElement, unknown, unknown>) => {
        const cur = getSourcePointer(event.sourceEvent);
        if (!startPointer || !cur) return;
        const dx = cur.x - startPointer.x;
        const dy = cur.y - startPointer.y;
        if (!moved) {
          if (Math.hypot(dx, dy) < dragThresholdPx) return;
          moved = true;
          draggingNodeId.value = nodeId;
          options.onUserInteract?.();
        }
        const k = transform.value.k || 1;
        options.onNodeMove(
          nodeId,
          Math.round((startWorld.x + dx / k) * 10) / 10,
          Math.round((startWorld.y + dy / k) * 10) / 10
        );
      })
      .on('end', () => {
        const wasDrag = moved;
        draggingNodeId.value = null;
        startPointer = null;
        moved = false;
        if (!wasDrag) {
          options.onUserInteract?.();
          options.onNodeClick(nodeId);
        }
      });

    select<SVGGElement, unknown>(el).call(behavior);
  }

  function teardown() {
    resizeObserver?.disconnect();
    resizeObserver = null;
    for (const el of boundNodeEls.values()) select(el).on('.drag', null);
    boundNodeEls.clear();
    if (options.svgRef.value) select(options.svgRef.value).on('.zoom', null);
    zoomBehavior = null;
  }

  function initForSvg(svgEl: SVGSVGElement) {
    teardown();
    setupZoom(svgEl);
    lastViewportSize = { width: svgEl.clientWidth, height: svgEl.clientHeight };
    requestAnimationFrame(() => fitToView(false));

    if (typeof ResizeObserver !== 'undefined') {
      resizeObserver = new ResizeObserver((entries) => {
        const rect = entries[0]?.contentRect;
        if (!rect) return;
        const w = Math.round(rect.width);
        const h = Math.round(rect.height);
        if (w <= 0 || h <= 0) return;

        const widthChanged = w !== lastViewportSize.width;
        const heightChanged = h !== lastViewportSize.height;
        const wasEmpty = lastViewportSize.width === 0 || lastViewportSize.height === 0;
        lastViewportSize = { width: w, height: h };

        // Preserve user zoom/pan when fullscreen docked inspector opens/closes (height-only change)
        if (wasEmpty || widthChanged || (heightChanged && !options.preserveOnHeightResize?.value)) {
          fitToView(false);
        }
      });
      resizeObserver.observe(svgEl);
    }
  }

  watch(options.svgRef, (el) => (el ? initForSvg(el) : teardown()), { flush: 'post' });
  onMounted(() => {
    if (options.svgRef.value) initForSvg(options.svgRef.value);
  });
  onUnmounted(teardown);

  return {
    transform,
    zoomPercent,
    draggingNodeId,
    isPanning,
    fitToView,
    zoomIn: () => zoomBy(1.28),
    zoomOut: () => zoomBy(1 / 1.28),
    bindNodeDrag,
    shouldIgnoreClick: () => Date.now() < suppressClickUntil,
  };
}
