import Link from "next/link";

const LINKS = [
  { href: "/", label: "Marche" },
  { href: "/compare", label: "Comparaison" },
  { href: "/reports", label: "Rapports" },
  { href: "/qa", label: "Q&A" },
  { href: "/realtime", label: "Temps reel" },
];

export function SiteNav() {
  return (
    <header className="topbar">
      <div className="brand-block">
        <p className="brand-kicker">BRVM Analyst AI</p>
        <h1 className="brand-title">Dossier de decision boursiere</h1>
      </div>
      <nav className="nav-links" aria-label="Navigation principale">
        {LINKS.map((item) => (
          <Link key={item.href} href={item.href} className="nav-link">
            {item.label}
          </Link>
        ))}
      </nav>
    </header>
  );
}
