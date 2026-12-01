/**
 * Rectangular inline SVG flags (24x16 aspect) so Windows / Linux / Android
 * never fall back to broken two-letter ISO codes like "KE" or "CM".
 */
export function CountryFlagSvg({
  code,
  className = "",
  width = 22,
  height = 15,
}: {
  code: string;
  className?: string;
  width?: number;
  height?: number;
}) {
  const c = code.trim().toUpperCase();

  return (
    <svg
      width={width}
      height={height}
      viewBox="0 0 24 16"
      className={`flag-svg ${className}`.trim()}
      role="img"
      aria-label={`${c} flag`}
      style={{
        display: "inline-block",
        verticalAlign: "middle",
        borderRadius: 2,
        boxShadow: "0 0 0 1px rgba(15, 23, 42, 0.14)",
        flexShrink: 0,
      }}
    >
      {renderFlagPaths(c)}
    </svg>
  );
}

function renderFlagPaths(code: string) {
  switch (code) {
    case "KE":
      return (
        <>
          <rect width="24" height="5" fill="#111111" />
          <rect y="5" width="24" height="1" fill="#ffffff" />
          <rect y="6" width="24" height="4" fill="#b91c1c" />
          <rect y="10" width="24" height="1" fill="#ffffff" />
          <rect y="11" width="24" height="5" fill="#15803d" />
          <ellipse cx="12" cy="8" rx="2.1" ry="3.8" fill="#991b1b" stroke="#ffffff" strokeWidth="0.6" />
          <ellipse cx="12" cy="8" rx="0.6" ry="2.5" fill="#111111" />
        </>
      );
    case "CM":
      return (
        <>
          <rect width="8" height="16" fill="#15803d" />
          <rect x="8" width="8" height="16" fill="#dc2626" />
          <rect x="16" width="8" height="16" fill="#facc15" />
          <polygon points="12,5.3 12.7,7.2 14.7,7.2 13.1,8.4 13.7,10.3 12,9.1 10.3,10.3 10.9,8.4 9.3,7.2 11.3,7.2" fill="#facc15" />
        </>
      );
    case "GH":
      return (
        <>
          <rect width="24" height="5.33" fill="#dc2626" />
          <rect y="5.33" width="24" height="5.34" fill="#facc15" />
          <rect y="10.67" width="24" height="5.33" fill="#15803d" />
          <polygon points="12,5.6 12.6,7.3 14.3,7.3 12.9,8.3 13.5,10 12,9 10.5,10 11.1,8.3 9.7,7.3 11.4,7.3" fill="#111111" />
        </>
      );
    case "CI":
      return (
        <>
          <rect width="8" height="16" fill="#f97316" />
          <rect x="8" width="8" height="16" fill="#ffffff" />
          <rect x="16" width="8" height="16" fill="#16a34a" />
        </>
      );
    case "GN":
      return (
        <>
          <rect width="8" height="16" fill="#dc2626" />
          <rect x="8" width="8" height="16" fill="#facc15" />
          <rect x="16" width="8" height="16" fill="#16a34a" />
        </>
      );
    case "SN":
      return (
        <>
          <rect width="8" height="16" fill="#15803d" />
          <rect x="8" width="8" height="16" fill="#facc15" />
          <rect x="16" width="8" height="16" fill="#dc2626" />
          <polygon points="12,5.6 12.6,7.3 14.3,7.3 12.9,8.3 13.5,10 12,9 10.5,10 11.1,8.3 9.7,7.3 11.4,7.3" fill="#15803d" />
        </>
      );
    case "ZA":
      return (
        <>
          <rect width="24" height="5.5" fill="#dc2626" />
          <rect y="5.5" width="24" height="5" fill="#ffffff" />
          <rect y="10.5" width="24" height="5.5" fill="#1d4ed8" />
          <polygon points="0,0 11,8 0,16" fill="#ffffff" />
          <polygon points="0,1.6 9.2,8 0,14.4" fill="#15803d" />
          <rect x="8.5" y="6.3" width="15.5" height="3.4" fill="#15803d" />
          <polygon points="0,3.2 6.4,8 0,12.8" fill="#facc15" />
          <polygon points="0,4.5 4.8,8 0,11.5" fill="#111111" />
        </>
      );
    case "GA":
      return (
        <>
          <rect width="24" height="5.33" fill="#16a34a" />
          <rect y="5.33" width="24" height="5.34" fill="#facc15" />
          <rect y="10.67" width="24" height="5.33" fill="#2563eb" />
        </>
      );
    case "CG":
      return (
        <>
          <rect width="24" height="16" fill="#facc15" />
          <polygon points="0,0 16,0 0,16" fill="#16a34a" />
          <polygon points="24,0 24,16 8,16" fill="#dc2626" />
        </>
      );
    case "CD":
      return (
        <>
          <rect width="24" height="16" fill="#0284c7" />
          <polygon points="0,13.5 21,0 24,0 24,2.5 3,16 0,16" fill="#facc15" />
          <polygon points="0,14.5 22.5,0 24,0 24,1.5 1.5,16 0,16" fill="#dc2626" />
          <polygon points="4.2,2.2 4.7,3.6 6.2,3.6 5,4.4 5.4,5.8 4.2,5 3,5.8 3.4,4.4 2.2,3.6 3.7,3.6" fill="#facc15" />
        </>
      );
    case "VN":
    case "VI":
      return (
        <>
          <rect width="24" height="16" fill="#da251d" />
          <polygon points="12,3.5 13.1,6.7 16.5,6.7 13.7,8.7 14.8,12 12,10 9.2,12 10.3,8.7 7.5,6.7 10.9,6.7" fill="#ffff00" />
        </>
      );
    case "FR":
      return (
        <>
          <rect width="8" height="16" fill="#1d4ed8" />
          <rect x="8" width="8" height="16" fill="#ffffff" />
          <rect x="16" width="8" height="16" fill="#dc2626" />
        </>
      );
    case "EN":
    case "GB":
    default:
      return (
        <>
          <rect width="24" height="16" fill="#1e3a8a" />
          <path d="M0,0 L24,16 M24,0 L0,16" stroke="#ffffff" strokeWidth="2.8" />
          <path d="M0,0 L24,16 M24,0 L0,16" stroke="#dc2626" strokeWidth="1.2" />
          <rect x="10" width="4" height="16" fill="#ffffff" />
          <rect y="6" width="24" height="4" fill="#ffffff" />
          <rect x="10.8" width="2.4" height="16" fill="#dc2626" />
          <rect y="6.8" width="24" height="2.4" fill="#dc2626" />
        </>
      );
  }
}
