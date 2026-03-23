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
		themes: {
			sentimental: {
				dark: true,
				colors: {
					background: "#0e1a2b",
					surface: "#102033",
					primary: "#f59e0b",
					secondary: "#0ea5e9",
					success: "#10b981",
					error: "#ef4444",
					info: "#38bdf8",
					warning: "#f97316",
				},
			},
		},
	},
	icons: {
		defaultSet: "mdi",
	},
});

createApp(App).use(vuetify).mount("#root");
