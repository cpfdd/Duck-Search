const NAV_ITEMS = [
  { href: "/", label: "线索地图" },
  { href: "/story", label: "事件经过" },
  { href: "/faq", label: "常见问题" },
  { href: "/submit", label: "提交线索" }
];

function isActive(pathname: string, href: string) {
  if (href === "/") return pathname === "/";
  return pathname.startsWith(href);
}

export default function PublicSiteNav() {
  const pathname = window.location.pathname;

  return (
    <header className="public-nav-shell">
      <div className="public-nav">
        <a className="public-nav-brand" href="/">
          <strong>Duck-Search</strong>
          <span>武汉漂流鸭群线索地图</span>
        </a>
        <nav className="public-nav-links" aria-label="站点导航">
          {NAV_ITEMS.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className={isActive(pathname, item.href) ? "public-nav-link active" : "public-nav-link"}
              aria-current={isActive(pathname, item.href) ? "page" : undefined}
            >
              {item.label}
            </a>
          ))}
        </nav>
      </div>
    </header>
  );
}
