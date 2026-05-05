import { createRouter, createWebHashHistory } from "vue-router";
import LandingPage from "../views/LandingPage.vue";
import ChatView from "../views/ChatView.vue";
import AuthView        from "../views/AuthView.vue";
import PreferencesView from "../views/PreferencesView.vue";

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: "/",            component: LandingPage },
    { path: "/login",       component: AuthView },
    { path: "/chat",        component: ChatView,        meta: { requiresAuth: true } },
    { path: "/preferences", component: PreferencesView, meta: { requiresAuth: true } },
  ],
});

router.beforeEach((to) => {
  const loggedIn = !!localStorage.getItem("vs_token");
  if (to.meta.requiresAuth && !loggedIn) return "/login";
  if (to.path === "/login" && loggedIn) return "/chat";
});

export default router;
