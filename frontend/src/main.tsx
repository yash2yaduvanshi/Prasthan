import "./fonts.css";
import { StrictMode, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import type { Claims, Report } from "./api";
import { CheckPage } from "./pages/Check";
import { FamilyPage } from "./pages/Family";
import { HelpPage } from "./pages/Help";
import { JourneyPage } from "./pages/Journey";
import { TripPage } from "./pages/Trip";
import "./styles.css";
import { AppProvider, useApp } from "./ui";

// Links to a trip keep their secret after the "#", which browsers never send to a server or put in logs.
function useRoute(): string[] {
  const read = () => window.location.hash.replace(/^#\/?/, "").split("/");
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const update = () => { setRoute(read()); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return route;
}

function App() {
  const { s, toggle, lang } = useApp();
  const [page, token] = useRoute();
  const [offer, setOffer] = useState<{ claims: Claims; report: Report } | null>(null);
  const privatePage = page === "trip" || page === "family";
  const link = (to: string, label: string) => (
    <a href={"#/" + to} aria-current={(page || "") === to ? "page" : undefined}>{label}</a>
  );
  return (
    <>
      <header className="bar no-print">
        {page === "trip" ? <span className="name">प्रस्थान</span> : <a className="name" href="#/">प्रस्थान <span>Prasthan</span></a>}
        {!privatePage && <nav>{link("", s.nav.check)}{link("journey", s.nav.journey)}{link("help", s.nav.help)}</nav>}
        <button type="button" className="lang" onClick={toggle} lang={lang === "en" ? "hi" : "en"}>{s.common.lang}</button>
      </header>
      <main>
        {page === "journey" ? <JourneyPage offer={offer} />
          : page === "trip" && token ? <TripPage token={token} />
          : page === "family" && token ? <FamilyPage token={token} />
          : page === "help" ? <HelpPage />
          : <CheckPage onOffer={setOffer} />}
      </main>
      {page !== "trip" && <footer className="no-print"><p>{s.common.foot}</p></footer>}
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><AppProvider><App /></AppProvider></StrictMode>);
