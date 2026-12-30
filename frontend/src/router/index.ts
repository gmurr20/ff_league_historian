import { createRouter, createWebHistory } from 'vue-router';
import type { RouteRecordRaw } from 'vue-router';

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'standings',
    component: () => import('@/views/StandingsView.vue'),
    meta: { title: 'Standings' },
  },
  {
    path: '/earnings',
    name: 'earnings',
    component: () => import('@/views/EarningsView.vue'),
    meta: { title: 'Earnings' },
  },
  {
    path: '/hall-of-fame',
    alias: '/trophy-room',
    name: 'hall-of-fame',
    component: () => import('@/views/HallOfFameView.vue'),
    meta: { title: 'Trophy Room' },
  },
  {
    path: '/trades',
    name: 'trades',
    component: () => import('@/views/TradesView.vue'),
    meta: { title: 'Trades' },
  },
  {
    path: '/drafts',
    name: 'drafts',
    component: () => import('@/views/DraftView.vue'),
    meta: { title: 'Drafts' },
  },
  {
    path: '/draft',
    redirect: '/drafts',
  },
  {
    path: '/waivers',
    redirect: { path: '/trades', query: { tab: 'waivers' } },
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/',
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(_to, _from, savedPosition) {
    if (savedPosition) {
      return savedPosition;
    }
    return { top: 0 };
  },
});

export default router;
