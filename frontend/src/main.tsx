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
import { AppProvider, Icon, useApp } from "./ui";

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
  const { s, lang, setLang } = useApp();
  const [page, token] = useRoute();
  const [offer, setOffer] = useState<{ claims: Claims; report: Report } | null>(null);
  const privatePage = page === "trip" || page === "family";
  const link = (to: string, icon: "check" | "route" | "phone", label: string) => (
    <a href={"#/" + to} aria-current={(page || "") === to ? "page" : undefined}><Icon name={icon} /><span>{label}</span></a>
  );
  const brand = <><img src="/icon.svg" alt="" width="30" height="30" /><span>Prasthan</span></>;
  return (
    <>
      <header className="bar no-print">
        <div className="wrap">
          {privatePage ? <span className="brand">{brand}</span> : <a className="brand" href="#/">{brand}</a>}
          {!privatePage && <nav>{link("", "check", s.nav.check)}{link("journey", "route", s.nav.journey)}{link("help", "phone", s.nav.help)}</nav>}
          <div className="lang" role="group" aria-label="Language">
            <button type="button" lang="en" aria-pressed={lang === "en"} onClick={() => setLang("en")}>English</button>
            <button type="button" lang="hi" aria-pressed={lang === "hi"} onClick={() => setLang("hi")}>हिन्दी</button>
          </div>
        </div>
      </header>
      <main className="wrap">
        {page === "journey" ? <JourneyPage offer={offer} />
          : page === "trip" && token ? <TripPage token={token} />
          : page === "family" && token ? <FamilyPage token={token} />
          : page === "help" ? <HelpPage />
          : <CheckPage onOffer={setOffer} />}
      </main>
      {page !== "trip" && <footer className="no-print"><div className="wrap"><p>{s.common.foot}</p></div></footer>}
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><AppProvider><App /></AppProvider></StrictMode>);
