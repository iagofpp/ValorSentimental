import { createApp } from "vue";
import App from "./App.vue";
import "vuetify/styles";
import "@mdi/font/css/materialdesignicons.css";
import { createVuetify } from "vuetify";
import * as components from "vuetify/components";
import * as directives from "vuetify/directives";

const vuetify = createVuetify({
	components,
	directives,
	theme: {
		defaultTheme: "sentimental",
		defaultTheme: 'vsLight',
    themes: {
      vsLight: {
        dark: false,
        colors: {
          background: '#f6f7fb',
          surface: '#ffffff',
          primary: '#3b82f6',
        },
      },
      vsDark: {
        dark: true,
        colors: {
          background: '#0b1220',
          surface: '#0f172a',
          primary: '#60a5fa',
        },
      },
	},
	icons: {
		defaultSet: "mdi",
	},
});

createApp(App).use(vuetify).mount("#root");
