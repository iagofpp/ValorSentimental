import { createRouter, createWebHashHistory } from "vue-router";
import LandingPage from "../views/LandingPage.vue";
import ChatView from "../views/ChatView.vue";

export default createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: "/",     component: LandingPage },
    { path: "/chat", component: ChatView },
  ],
});
