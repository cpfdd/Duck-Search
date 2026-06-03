import type { GeoObjectType } from "./timelineTypes";

type Props = {
  type: GeoObjectType;
  label?: string | null;
  className?: string;
};

const ICONS: Record<string, string> = {
  aircraft: `
    <path d="M11.5 2.8 14 11l6.2 2.1c.5.2.8.7.6 1.2l-.2.4c-.2.4-.6.6-1 .5l-5.1-.9-1.8 5.5c-.1.4-.5.7-.9.7h-.6c-.4 0-.8-.3-.9-.7l-1.8-5.5-5.1.9c-.4.1-.8-.1-1-.5l-.2-.4c-.2-.5.1-1 .6-1.2L9 11l2.5-8.2Z"/>
    <path d="m7.2 20 4.3-2.2 4.3 2.2"/>
  `,
  vessel: `
    <path d="M4 12.4h16l-2.2 4.4c-.4.8-1.2 1.2-2.1 1.2H8.3c-.9 0-1.7-.5-2.1-1.2L4 12.4Z"/>
    <path d="M8 12.4V7.8h7.2l2 4.6"/>
    <path d="M9.2 7.8V4.6h4.1v3.2"/>
    <path d="M3 19.4c1.4 1 2.8 1 4.2 0 1.4 1 2.8 1 4.2 0 1.4 1 2.8 1 4.2 0 1.4 1 2.8 1 4.2 0"/>
  `,
  port: `
    <path d="M4 19h16"/>
    <path d="M7 19V8h9v11"/>
    <path d="M7 8 16 4v4"/>
    <path d="M11 8v11"/>
    <path d="M16 8h3v4"/>
    <path d="M18.5 12v2.2"/>
    <path d="M8.4 12h6.2"/>
    <path d="M8.4 15.4h6.2"/>
  `,
  corridor: `
    <path d="M4 17c3.4-6.2 8.5-8.3 16-6.3"/>
    <path d="M5 8.5c4.8 1.8 8.8.7 12-3.3"/>
    <circle cx="5" cy="17" r="1.8"/>
    <circle cx="19" cy="10.7" r="1.8"/>
  `,
  facility: `
    <path d="M4 19V9.8l5 3V9.8l5 3V7.4l3.8-2.2V19"/>
    <path d="M7 16h2"/>
    <path d="M12 16h2"/>
    <path d="M16.5 16h1.4"/>
  `,
  energy_asset: `
    <path d="M13 2.8 6.5 13h5L10 21.2 17.6 10h-5.2L13 2.8Z"/>
    <path d="M5.2 20h13.6"/>
  `,
  weather_system: `
    <path d="M7.2 17.2h9.4a3.5 3.5 0 0 0 .5-7 5.4 5.4 0 0 0-10.3 1.1 3 3 0 0 0 .4 5.9Z"/>
    <path d="M8.2 20.1c2 .9 4.3.6 6-.8"/>
  `,
  conflict_zone: `
    <circle cx="12" cy="12" r="7.4"/>
    <circle cx="12" cy="12" r="2.4"/>
    <path d="M12 2.7v4"/>
    <path d="M12 17.3v4"/>
    <path d="M2.7 12h4"/>
    <path d="M17.3 12h4"/>
  `,
  logistics_node: `
    <path d="m12 3.8 7 3.9v8.6l-7 3.9-7-3.9V7.7l7-3.9Z"/>
    <path d="m5.4 7.9 6.6 3.8 6.6-3.8"/>
    <path d="M12 11.7v8.1"/>
  `,
  transport_route: `
    <path d="M3.5 17.2c4.1-4 8.6-5.7 13.4-5"/>
    <path d="m15.9 7.2 5 3.1-5.4 2.4-4.4-1.6 3.6-3.5c.3-.3.8-.4 1.2-.4Z"/>
    <path d="m10.6 11.2-3.1-2"/>
    <path d="m10.9 13.6-2.2 2.3"/>
  `,
  market_topic: `
    <path d="M4 19h16"/>
    <path d="M6 15.5 10 12l3 2 5-6"/>
    <path d="M16 8h2.8v2.8"/>
  `,
  source_actor: `
    <circle cx="12" cy="8" r="3"/>
    <path d="M5.5 20c.8-3.2 3.1-5 6.5-5s5.7 1.8 6.5 5"/>
    <path d="M4.2 7.8a8.8 8.8 0 0 1 2.1-3.1"/>
    <path d="M19.8 7.8a8.8 8.8 0 0 0-2.1-3.1"/>
  `,
  unknown: `
    <path d="M12 3.5 19.5 12 12 20.5 4.5 12 12 3.5Z"/>
    <circle cx="12" cy="12" r="2.4"/>
  `
};

export function ObjectIcon({ type, label, className = "object-icon" }: Props) {
  return (
    <span
      aria-label={label ? `${label} ${type} icon` : `${type} icon`}
      className={`${className} ${type}`}
      dangerouslySetInnerHTML={{ __html: objectIconMarkup(type, label) }}
      role="img"
    />
  );
}

export function objectIconMarkup(type: GeoObjectType, label?: string | null) {
  const kind = objectIconKind(type, label);
  return `<svg class="object-svg" viewBox="0 0 24 24" aria-hidden="true">${ICONS[kind]}</svg>`;
}

function objectIconKind(type: GeoObjectType, label?: string | null) {
  const text = (label ?? "").toLowerCase();
  if (/\b(aircraft|airplane|plane|flight|drone|uav|airspace)\b/.test(text)) return "aircraft";
  if (/\b(vessel|ship|tanker|carrier|boat|merchant)\b/.test(text)) return "vessel";
  if (/\b(port|terminal|berth|harbor|harbour)\b/.test(text)) return "port";
  if (/\b(corridor|route|strait|canal|lane)\b/.test(text)) return "corridor";

  return {
    vessel: "vessel",
    port: "port",
    corridor: "corridor",
    facility: "facility",
    energy_asset: "energy_asset",
    weather_system: "weather_system",
    conflict_zone: "conflict_zone",
    logistics_node: "logistics_node",
    transport_route: "transport_route",
    market_topic: "market_topic",
    source_actor: "source_actor",
    unknown: "unknown"
  }[type];
}
