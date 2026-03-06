import Chat from "./components/Chat";
import "./index.css";

export default function App() {
  return (
    <div className="app-wrapper">
      <header className="app-header">
        <h1>ValorSentimental 💬</h1>
        <p>Chatbot con análisis de sentimiento — robertuito (ES)</p>
      </header>
      <main>
        <Chat />
      </main>
    </div>
  );
}
