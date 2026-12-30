import { ref, computed, watch, type Ref } from 'vue';
import type { TopTradePartner, TradeDetail } from '@/types/api';
import { useLeagueMeta } from '@/composables/useLeagueMeta';
import type { GraphBounds } from './useDiagramCanvas';

export const AVATAR_RING_RADIUS = 33;

export interface Point2D {
  x: number;
  y: number;
}

export interface AllianceNode {
  id: number;
  name: string;
  teamName: string;
  avatarUrl: string | null;
  isActive: boolean;
  totalTrades: number;
  totalAssetsMoved: number;
  netStarterPoints: number;
  netRosPoints: number;
  partnerIds: Set<number>;
  x: number;
  y: number;
}

export interface AllianceEdge {
  key: string;
  sourceId: number;
  targetId: number;
  source: AllianceNode;
  target: AllianceNode;
  partner?: TopTradePartner;
  tradeCount: number;
  totalAssetsExchanged: number;
  netStarterPointsDiff: number; // signed from source (manager_a) perspective
  starterLeaderId: number | null;
  starterLeaderName: string | null;
  starterSwingAbs: number;
  strokeWidth: number;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  cx: number;
  cy: number;
  midX: number;
  midY: number;
  pathD: string;
}

interface RawNode {
  id: number;
  name: string;
  teamName: string;
  avatarUrl: string | null;
  isActive: boolean;
  totalTrades: number;
  totalAssetsMoved: number;
  netStarterPoints: number;
  netRosPoints: number;
  partnerIds: Set<number>;
}

interface RawEdge {
  key: string;
  sourceId: number;
  targetId: number;
  partner?: TopTradePartner;
  tradeCount: number;
  totalAssetsExchanged: number;
  netStarterPointsDiff: number;
}

export function makeAllianceKey(a: number, b: number): string {
  return a < b ? `${a}-${b}` : `${b}-${a}`;
}

function quadPoint(
  x1: number,
  y1: number,
  cx: number,
  cy: number,
  x2: number,
  y2: number,
  t: number
): Point2D {
  const mt = 1 - t;
  return {
    x: mt * mt * x1 + 2 * mt * t * cx + t * t * x2,
    y: mt * mt * y1 + 2 * mt * t * cy + t * t * y2,
  };
}

/**
 * Measures clearance from a badge point (px, py) to every node's avatar ring
 * and downward nameplate box ([-80..+80] x [+28..+62]). Positive = no overlap.
 */
function minBadgeClearance(px: number, py: number, nodes: AllianceNode[]): number {
  const badgeR = 14;
  let minClear = Infinity;

  for (const n of nodes) {
    // Avatar ring clearance
    const avatarClear = Math.hypot(px - n.x, py - n.y) - (AVATAR_RING_RADIUS + badgeR + 2);
    if (avatarClear < minClear) minClear = avatarClear;

    // Nameplate rectangle clearance (box around local [-78..+78], [+30..+60])
    const left = n.x - 80;
    const right = n.x + 80;
    const top = n.y + 28;
    const bottom = n.y + (n.isActive ? 58 : 64);

    const clampedX = Math.max(left, Math.min(px, right));
    const clampedY = Math.max(top, Math.min(py, bottom));
    const distToBox = Math.hypot(px - clampedX, py - clampedY);
    const inside = px >= left && px <= right && py >= top && py <= bottom;
    const plateClear = inside ? -badgeR - 10 : distToBox - (badgeR + 3);
    if (plateClear < minClear) minClear = plateClear;
  }

  return minClear;
}

/**
 * Computes a gentle quadratic Bezier edge trimmed to avatar ring radii, bowing
 * away from the centroid and avoiding node nameplate collisions for its count pill.
 */
function buildCurvedEdgeGeometry(
  s: AllianceNode,
  t: AllianceNode,
  allNodes: AllianceNode[],
  centroid: Point2D
) {
  const dx = t.x - s.x;
  const dy = t.y - s.y;
  const dist = Math.hypot(dx, dy);

  if (dist <= AVATAR_RING_RADIUS * 2 + 8) {
    const mx = Math.round(((s.x + t.x) / 2) * 10) / 10;
    const my = Math.round(((s.y + t.y) / 2) * 10) / 10;
    return {
      x1: s.x,
      y1: s.y,
      x2: t.x,
      y2: t.y,
      cx: mx,
      cy: my,
      midX: mx,
      midY: my,
      pathD: `M ${s.x} ${s.y} L ${t.x} ${t.y}`,
    };
  }

  const mx = (s.x + t.x) / 2;
  const my = (s.y + t.y) / 2;
  const nx = -dy / dist;
  const ny = dx / dist;

  // Prefer bowing outward from the graph centroid (or upward if centered)
  const outDot = (mx - centroid.x) * nx + (my - centroid.y) * ny;
  const primaryDir = Math.abs(outDot) > 8 ? (outDot >= 0 ? 1 : -1) : ny <= 0 ? 1 : -1;
  const baseBow = Math.min(46, Math.max(18, dist * 0.14));

  const candidateSpecs = [
    { dir: primaryDir, bow: baseBow },
    { dir: -primaryDir, bow: baseBow },
    { dir: primaryDir, bow: baseBow * 1.45 },
    { dir: -primaryDir, bow: baseBow * 1.45 },
  ];

  const tSamples = [0.5, 0.42, 0.58, 0.35, 0.65];

  let best = {
    score: -Infinity,
    x1: s.x,
    y1: s.y,
    x2: t.x,
    y2: t.y,
    cx: mx,
    cy: my,
    midX: mx,
    midY: my,
  };

  for (let cIdx = 0; cIdx < candidateSpecs.length; cIdx++) {
    const spec = candidateSpecs[cIdx];
    const cx = mx + spec.dir * nx * spec.bow;
    const cy = my + spec.dir * ny * spec.bow;

    // Trim endpoints along initial/final Bezier tangents toward control point
    const sDx = cx - s.x;
    const sDy = cy - s.y;
    const sLen = Math.hypot(sDx, sDy) || 1;
    const x1 = s.x + (sDx / sLen) * AVATAR_RING_RADIUS;
    const y1 = s.y + (sDy / sLen) * AVATAR_RING_RADIUS;

    const tDx = cx - t.x;
    const tDy = cy - t.y;
    const tLen = Math.hypot(tDx, tDy) || 1;
    const x2 = t.x + (tDx / tLen) * AVATAR_RING_RADIUS;
    const y2 = t.y + (tDy / tLen) * AVATAR_RING_RADIUS;

    for (const u of tSamples) {
      const pt = quadPoint(x1, y1, cx, cy, x2, y2, u);
      const clear = minBadgeClearance(pt.x, pt.y, allNodes);
      // Small preference for primary curve and centered badge when clearance is good
      const centerBonus = u === 0.5 ? 6 : 0;
      const curveBonus = cIdx === 0 ? 4 : cIdx === 1 ? 2 : 0;
      const score = Math.min(clear, 24) + centerBonus + curveBonus;

      if (score > best.score) {
        best = { score, x1, y1, x2, y2, cx, cy, midX: pt.x, midY: pt.y };
      }
      if (clear >= 10 && u === 0.5 && cIdx === 0) break;
    }
    if (best.score >= 20 && cIdx === 0) break;
  }

  const r = (v: number) => Math.round(v * 10) / 10;
  const x1 = r(best.x1);
  const y1 = r(best.y1);
  const x2 = r(best.x2);
  const y2 = r(best.y2);
  const cx = r(best.cx);
  const cy = r(best.cy);
  const midX = r(best.midX);
  const midY = r(best.midY);

  return {
    x1,
    y1,
    x2,
    y2,
    cx,
    cy,
    midX,
    midY,
    pathD: `M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}`,
  };
}

/**
 * Deterministic circular + spring-collision layout:
 * - Compact mobile-aware aspect ratio so 375px portrait zooms ~70%+ with crisp labels
 * - Places frequent partners adjacent around the ring to reduce edge crossings
 * - Guarantees >= 158px center spacing and zero nameplate overlap
 */
function computeDefaultPositions(
  nodes: RawNode[],
  edges: RawEdge[],
  isCompactMobile: boolean
): Record<number, Point2D> {
  const n = nodes.length;
  const result: Record<number, Point2D> = {};
  if (n === 0) return result;

  if (n === 1) {
    result[nodes[0].id] = { x: 0, y: 0 };
    return result;
  }

  if (n === 2) {
    const sorted = [...nodes].sort((a, b) => a.id - b.id);
    const half = isCompactMobile ? 105 : 130;
    result[sorted[0].id] = { x: -half, y: 0 };
    result[sorted[1].id] = { x: half, y: 0 };
    return result;
  }

  const edgeWeight = new Map<string, number>();
  for (const e of edges) {
    edgeWeight.set(makeAllianceKey(e.sourceId, e.targetId), e.tradeCount);
  }
  const weightBetween = (a: number, b: number) =>
    edgeWeight.get(makeAllianceKey(a, b)) ?? 0;

  const remaining = [...nodes].sort(
    (a, b) => b.totalTrades - a.totalTrades || a.id - b.id
  );
  const ordered: RawNode[] = [remaining.shift()!];

  while (remaining.length > 0) {
    const headId = ordered[0].id;
    const tailId = ordered[ordered.length - 1].id;
    let bestIdx = 0;
    let bestScore = -1;
    let prepend = false;

    for (let i = 0; i < remaining.length; i++) {
      const cand = remaining[i];
      const wTail = weightBetween(tailId, cand.id);
      const wHead = weightBetween(headId, cand.id);
      if (wTail > bestScore) {
        bestScore = wTail;
        bestIdx = i;
        prepend = false;
      }
      if (wHead > bestScore) {
        bestScore = wHead;
        bestIdx = i;
        prepend = true;
      }
    }

    const [picked] = remaining.splice(bestIdx, 1);
    if (prepend) ordered.unshift(picked);
    else ordered.push(picked);
  }

  const minArc = isCompactMobile ? 164 : 190;
  const baseRadius = Math.max(isCompactMobile ? 148 : 176, (n * minArc) / (2 * Math.PI));
  const rx = baseRadius * (isCompactMobile ? 0.94 : 1.14);
  const ry = baseRadius * (isCompactMobile ? 0.96 : 0.88);

  const pos = ordered.map((node, i) => {
    const theta = -Math.PI / 2 + (2 * Math.PI * i) / n;
    return { id: node.id, x: rx * Math.cos(theta), y: ry * Math.sin(theta) };
  });

  const idxById = new Map<number, number>();
  pos.forEach((p, idx) => idxById.set(p.id, idx));

  const minCenterDist = isCompactMobile ? 158 : 176;
  const boxMinX = isCompactMobile ? 158 : 168;
  const boxMinY = isCompactMobile ? 106 : 114;

  for (let iter = 0; iter < 55; iter++) {
    const fx = new Array<number>(n).fill(0);
    const fy = new Array<number>(n).fill(0);

    for (const e of edges) {
      const ia = idxById.get(e.sourceId);
      const ib = idxById.get(e.targetId);
      if (ia === undefined || ib === undefined) continue;
      const dx = pos[ib].x - pos[ia].x;
      const dy = pos[ib].y - pos[ia].y;
      const dist = Math.hypot(dx, dy) || 1;
      const ideal = Math.max(minCenterDist + 14, (isCompactMobile ? 210 : 245) - Math.min(e.tradeCount, 6) * 8);
      if (dist > ideal) {
        const pull = (dist - ideal) * 0.015 * Math.log1p(e.tradeCount);
        const ux = dx / dist;
        const uy = dy / dist;
        fx[ia] += ux * pull;
        fy[ia] += uy * pull;
        fx[ib] -= ux * pull;
        fy[ib] -= uy * pull;
      }
    }

    for (let i = 0; i < n; i++) {
      for (let j = i + 1; j < n; j++) {
        const dx = pos[j].x - pos[i].x;
        const dy = pos[j].y - pos[i].y;
        const dist = Math.hypot(dx, dy) || 0.01;
        const ux = dx / dist;
        const uy = dy / dist;

        if (dist < minCenterDist) {
          const push = (minCenterDist - dist) * 0.35;
          fx[i] -= ux * push;
          fy[i] -= uy * push;
          fx[j] += ux * push;
          fy[j] += uy * push;
        }

        const overlapX = boxMinX - Math.abs(dx);
        const overlapY = boxMinY - Math.abs(dy);
        if (overlapX > 0 && overlapY > 0) {
          if (overlapX < overlapY) {
            const sign = dx >= 0 ? 1 : -1;
            const shift = overlapX * 0.45;
            fx[i] -= sign * shift;
            fx[j] += sign * shift;
          } else {
            const sign = dy >= 0 ? 1 : -1;
            const shift = overlapY * 0.45;
            fy[i] -= sign * shift;
            fy[j] += sign * shift;
          }
        }
      }
    }

    for (let i = 0; i < n; i++) {
      fx[i] -= pos[i].x * 0.005;
      fy[i] -= pos[i].y * 0.005;
      pos[i].x += Math.max(-24, Math.min(24, fx[i]));
      pos[i].y += Math.max(-24, Math.min(24, fy[i]));
    }
  }

  const avgX = pos.reduce((s, p) => s + p.x, 0) / n;
  const avgY = pos.reduce((s, p) => s + p.y, 0) / n;
  for (const p of pos) {
    result[p.id] = {
      x: Math.round((p.x - avgX) * 10) / 10,
      y: Math.round((p.y - avgY) * 10) / 10,
    };
  }

  return result;
}

export function useAllianceGraph(
  partners: Ref<TopTradePartner[]>,
  trades: Ref<TradeDetail[]>,
  isAllTime: Ref<boolean>,
  isCompactMobile: Ref<boolean>
) {
  const { isManagerActive } = useLeagueMeta();

  const showInactive = ref(false);
  const customPositions = ref<Record<number, Point2D>>({});
  const layoutVersion = ref(0);

  const rawGraph = computed(() => {
    const nodeMap = new Map<number, RawNode>();
    const pairTradeCounts = new Map<string, number>();
    const pairStarterNet = new Map<string, number>();

    const ensureNode = (
      id: number,
      name: string,
      teamName: string,
      avatarUrl: string | null
    ): RawNode => {
      let existing = nodeMap.get(id);
      if (!existing) {
        existing = {
          id,
          name,
          teamName,
          avatarUrl,
          isActive: isManagerActive(id),
          totalTrades: 0,
          totalAssetsMoved: 0,
          netStarterPoints: 0,
          netRosPoints: 0,
          partnerIds: new Set<number>(),
        };
        nodeMap.set(id, existing);
      } else {
        if (!existing.avatarUrl && avatarUrl) existing.avatarUrl = avatarUrl;
        if (!existing.teamName && teamName) existing.teamName = teamName;
      }
      return existing;
    };

    for (const tr of trades.value) {
      if (tr.sides.length < 2) continue;
      const [s0, s1] = tr.sides;
      const n0 = ensureNode(s0.manager_id, s0.manager_name, s0.team_name, s0.logo_url);
      const n1 = ensureNode(s1.manager_id, s1.manager_name, s1.team_name, s1.logo_url);

      n0.partnerIds.add(s1.manager_id);
      n1.partnerIds.add(s0.manager_id);

      const s0Starter = s0.total_starter_points_gained ?? 0;
      const s1Starter = s1.total_starter_points_gained ?? 0;
      n0.netStarterPoints += s0Starter - s1Starter;
      n1.netStarterPoints += s1Starter - s0Starter;
      n0.netRosPoints += (s0.total_ros_points_gained ?? 0) - (s1.total_ros_points_gained ?? 0);
      n1.netRosPoints += (s1.total_ros_points_gained ?? 0) - (s0.total_ros_points_gained ?? 0);

      const key = makeAllianceKey(s0.manager_id, s1.manager_id);
      pairTradeCounts.set(key, (pairTradeCounts.get(key) ?? 0) + 1);
      const diffForMin =
        s0.manager_id < s1.manager_id ? s0Starter - s1Starter : s1Starter - s0Starter;
      pairStarterNet.set(key, (pairStarterNet.get(key) ?? 0) + diffForMin);
    }

    const edgeMap = new Map<string, RawEdge>();
    for (const p of partners.value) {
      const nA = ensureNode(p.manager_a_id, p.manager_a_name, p.manager_a_team_name, p.manager_a_avatar_url);
      const nB = ensureNode(p.manager_b_id, p.manager_b_name, p.manager_b_team_name, p.manager_b_avatar_url);
      nA.totalTrades += p.trade_count;
      nB.totalTrades += p.trade_count;
      nA.totalAssetsMoved += p.total_assets_exchanged;
      nB.totalAssetsMoved += p.total_assets_exchanged;
      nA.partnerIds.add(p.manager_b_id);
      nB.partnerIds.add(p.manager_a_id);

      const key = makeAllianceKey(p.manager_a_id, p.manager_b_id);
      const tradeCount = pairTradeCounts.get(key) ?? p.trade_count ?? 1;
      const netStarter =
        typeof p.net_starter_points_differential === 'number'
          ? p.net_starter_points_differential
          : (pairStarterNet.get(key) ?? 0) * (p.manager_a_id < p.manager_b_id ? 1 : -1);

      edgeMap.set(key, {
        key,
        sourceId: p.manager_a_id,
        targetId: p.manager_b_id,
        partner: p,
        tradeCount,
        totalAssetsExchanged: p.total_assets_exchanged,
        netStarterPointsDiff: Math.round(netStarter * 10) / 10,
      });
    }

    for (const tr of trades.value) {
      if (tr.sides.length < 2) continue;
      const [s0, s1] = tr.sides;
      const key = makeAllianceKey(s0.manager_id, s1.manager_id);
      if (!edgeMap.has(key)) {
        const minId = Math.min(s0.manager_id, s1.manager_id);
        const maxId = Math.max(s0.manager_id, s1.manager_id);
        edgeMap.set(key, {
          key,
          sourceId: minId,
          targetId: maxId,
          tradeCount: pairTradeCounts.get(key) ?? 1,
          totalAssetsExchanged: s0.assets_received.length + s1.assets_received.length,
          netStarterPointsDiff: Math.round((pairStarterNet.get(key) ?? 0) * 10) / 10,
        });
      }
    }

    for (const node of nodeMap.values()) {
      if (node.totalTrades === 0) {
        let count = 0;
        for (const e of edgeMap.values()) {
          if (e.sourceId === node.id || e.targetId === node.id) count += e.tradeCount;
        }
        node.totalTrades = count;
      }
      node.netStarterPoints = Math.round(node.netStarterPoints * 10) / 10;
      node.netRosPoints = Math.round(node.netRosPoints * 10) / 10;
    }

    return {
      nodes: Array.from(nodeMap.values()),
      edges: Array.from(edgeMap.values()),
    };
  });

  const inactiveCount = computed(() => rawGraph.value.nodes.filter((n) => !n.isActive).length);

  const visibleRaw = computed(() => {
    const allNodes = rawGraph.value.nodes;
    const allEdges = rawGraph.value.edges;
    if (!isAllTime.value || showInactive.value) return { nodes: allNodes, edges: allEdges };

    const activeNodes = allNodes.filter((n) => n.isActive);
    if (activeNodes.length === 0) return { nodes: allNodes, edges: allEdges };

    const activeIds = new Set(activeNodes.map((n) => n.id));
    return {
      nodes: activeNodes,
      edges: allEdges.filter((e) => activeIds.has(e.sourceId) && activeIds.has(e.targetId)),
    };
  });

  const visiblePartners = computed<TopTradePartner[]>(() => {
    if (!isAllTime.value || showInactive.value) return partners.value;
    const activeIds = new Set(visibleRaw.value.nodes.map((n) => n.id));
    return partners.value.filter((p) => activeIds.has(p.manager_a_id) && activeIds.has(p.manager_b_id));
  });

  const defaultPositions = computed<Record<number, Point2D>>(() =>
    computeDefaultPositions(visibleRaw.value.nodes, visibleRaw.value.edges, isCompactMobile.value)
  );

  const layoutSignature = computed(
    () =>
      visibleRaw.value.nodes
        .map((n) => n.id)
        .sort((a, b) => a - b)
        .join(',') + `|${isAllTime.value ? 'all' : 'season'}|${isCompactMobile.value ? 'm' : 'd'}`
  );

  watch(layoutSignature, () => {
    customPositions.value = {};
    layoutVersion.value += 1;
  });

  const nodes = computed<AllianceNode[]>(() =>
    visibleRaw.value.nodes.map((n) => {
      const pos = customPositions.value[n.id] ?? defaultPositions.value[n.id] ?? { x: 0, y: 0 };
      return { ...n, x: pos.x, y: pos.y };
    })
  );

  const nodeMap = computed<Map<number, AllianceNode>>(
    () => new Map(nodes.value.map((n) => [n.id, n]))
  );

  const edges = computed<AllianceEdge[]>(() => {
    const list = nodes.value;
    const centroid: Point2D =
      list.length > 0
        ? {
            x: list.reduce((s, n) => s + n.x, 0) / list.length,
            y: list.reduce((s, n) => s + n.y, 0) / list.length,
          }
        : { x: 0, y: 0 };

    const result: AllianceEdge[] = [];
    for (const e of visibleRaw.value.edges) {
      const s = nodeMap.value.get(e.sourceId);
      const t = nodeMap.value.get(e.targetId);
      if (!s || !t) continue;

      const geom = buildCurvedEdgeGeometry(s, t, list, centroid);
      const strokeWidth = Math.min(8.5, Math.max(2.2, 1.4 + e.tradeCount * 1.4));
      const swingAbs = Math.abs(e.netStarterPointsDiff);

      let starterLeaderId: number | null = null;
      let starterLeaderName: string | null = null;
      if (e.netStarterPointsDiff > 0.05) {
        starterLeaderId = s.id;
        starterLeaderName = s.teamName || s.name;
      } else if (e.netStarterPointsDiff < -0.05) {
        starterLeaderId = t.id;
        starterLeaderName = t.teamName || t.name;
      }

      result.push({
        key: e.key,
        sourceId: e.sourceId,
        targetId: e.targetId,
        source: s,
        target: t,
        partner: e.partner,
        tradeCount: e.tradeCount,
        totalAssetsExchanged: e.totalAssetsExchanged,
        netStarterPointsDiff: e.netStarterPointsDiff,
        starterLeaderId,
        starterLeaderName,
        starterSwingAbs: Math.round(swingAbs * 10) / 10,
        strokeWidth,
        ...geom,
      });
    }
    return result;
  });

  // Full bounding box including avatar rings, nameplates, and curved edge pills
  const bounds = computed<GraphBounds>(() => {
    const list = nodes.value;
    if (list.length === 0) {
      return { minX: -180, minY: -140, maxX: 180, maxY: 140, width: 360, height: 280 };
    }

    let minX = Infinity;
    let minY = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;

    for (const n of list) {
      minX = Math.min(minX, n.x - 82);
      maxX = Math.max(maxX, n.x + 82);
      minY = Math.min(minY, n.y - 42);
      maxY = Math.max(maxY, n.y + 64);
    }

    for (const e of edges.value) {
      minX = Math.min(minX, e.midX - 18);
      maxX = Math.max(maxX, e.midX + 18);
      minY = Math.min(minY, e.midY - 18);
      maxY = Math.max(maxY, e.midY + 18);
    }

    return {
      minX,
      minY,
      maxX,
      maxY,
      width: Math.max(160, maxX - minX),
      height: Math.max(140, maxY - minY),
    };
  });

  const hasCustomLayout = computed(() => Object.keys(customPositions.value).length > 0);

  function setNodePosition(nodeId: number, x: number, y: number) {
    customPositions.value = { ...customPositions.value, [nodeId]: { x, y } };
  }

  function resetLayout() {
    customPositions.value = {};
    layoutVersion.value += 1;
  }

  return {
    nodes,
    edges,
    nodeMap,
    bounds,
    visiblePartners,
    inactiveCount,
    showInactive,
    hasCustomLayout,
    layoutVersion,
    setNodePosition,
    resetLayout,
  };
}
