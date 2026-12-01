const CODE39_MAP: Record<string, string> = {
  "0": "nnnwwnwnn", "1": "wnnwnnnnw", "2": "nnwwnnnnw", "3": "wnwwnnnnn",
  "4": "nnnwwnnnw", "5": "wnnwwnnnn", "6": "nnwwwnnnn", "7": "nnnwnnwnw",
  "8": "wnnwnnwnn", "9": "nnwwnnwnn", "A": "wnnnnwnnw", "B": "nnwnnwnnw",
  "C": "wnwnnwnnn", "D": "nnnnwwnnw", "E": "wnnnwwnnn", "F": "nnwnwwnnn",
  "G": "nnnnnwwnw", "H": "wnnnnwwnn", "I": "nnwnnwwnn", "J": "nnnnwwwnn",
  "K": "wnnnnnnww", "L": "nnwnnnnww", "M": "wnwnnnnwn", "N": "nnnnwnnww",
  "O": "wnnnwnnwn", "P": "nnwnwnnwn", "Q": "nnnnnnwww", "R": "wnnnnnwwn",
  "S": "nnwnnnwwn", "T": "nnnnwnwwn", "U": "wwnnnnnnw", "V": "nwwnnnnnw",
  "W": "wwwnnnnnn", "X": "nwnnwnnnw", "Y": "wwnnwnnnn", "Z": "nwwnwnnnn",
  "-": "nwnnnnwnw", ".": "wwnnnnwnn", " ": "nwwnnnwnn", "$": "nwnwnwnnn",
  "/": "nwnwnnnwn", "+": "nwnnnwnwn", "%": "nnnwnwnwn", "*": "nwnnwnwnn",
};

export function Code39BarcodeSvg({ value, height = 44 }: { value: string; height?: number }) {
  const sanitized = `*${value.toUpperCase().replace(/[^0-9A-Z. $/+%-]/g, "-")}*`;
  const bars: { x: number; w: number; isBar: boolean }[] = [];
  let cursor = 0;

  for (const ch of sanitized) {
    const pattern = CODE39_MAP[ch] ?? CODE39_MAP["-"];
    for (let i = 0; i < pattern.length; i += 1) {
      const w = pattern[i] === "w" ? 3 : 1;
      const isBar = i % 2 === 0;
      bars.push({ x: cursor, w, isBar });
      cursor += w;
    }
    cursor += 1; // inter-character narrow space
  }

  return (
    <svg
      role="img"
      aria-label={`Barcode ${value}`}
      viewBox={`0 0 ${Math.max(cursor, 1)} ${height}`}
      style={{ width: "100%", height: `${height}px`, display: "block", background: "#fff" }}
      preserveAspectRatio="none"
    >
      {bars
        .filter((b) => b.isBar)
        .map((b, idx) => (
          <rect key={idx} x={b.x} y={0} width={b.w} height={height} fill="#000" />
        ))}
    </svg>
  );
}
