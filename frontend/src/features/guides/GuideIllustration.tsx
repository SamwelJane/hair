import type { GuideIllustrationType } from "./guideTopics";

interface GuideIllustrationProps {
  type: GuideIllustrationType;
  title?: string;
  description?: string;
  decorative?: boolean;
}

export function GuideIllustration({ type, title, description, decorative = false }: GuideIllustrationProps) {
  const accessibility = decorative
    ? { "aria-hidden": true as const }
    : { role: "img" as const, "aria-labelledby": `guide-illustration-${type}-title guide-illustration-${type}-desc` };

  return (
    <svg className={`guide-illustration guide-illustration--${type}`} viewBox="0 0 400 240" fill="none" {...accessibility}>
      {!decorative && (
        <>
          <title id={`guide-illustration-${type}-title`}>{title}</title>
          <desc id={`guide-illustration-${type}-desc`}>{description}</desc>
        </>
      )}
      <rect x="1" y="1" width="398" height="238" rx="22" className="guide-illustration__bg" />
      {type === "choose" && (
        <g className="guide-drawing">
          <path d="M83 119C115 77 145 77 176 119s62 42 94 0 61-42 94 0" className="guide-drawing__line" />
          <circle cx="83" cy="119" r="37" className="guide-drawing__node" />
          <circle cx="216" cy="119" r="37" className="guide-drawing__node guide-drawing__node--warm" />
          <circle cx="363" cy="119" r="37" className="guide-drawing__node" />
          <path d="M68 119h30M83 104v30M201 119h30M216 104v30M348 119h30M363 104v30" className="guide-drawing__mark" />
          <path d="M83 81v-20M216 81v-20M363 81v-20M83 177v20M216 177v20M363 177v20" className="guide-drawing__stem" />
        </g>
      )}
      {type === "quality" && (
        <g className="guide-drawing">
          {[0, 1, 2].map((row) => (
            <g key={row} transform={`translate(0 ${row * 58})`}>
              <path d="M74 61h254" className="guide-drawing__track" />
              <path d="M87 61C125 30 153 30 191 61M105 61C145 42 180 42 218 61M128 61C172 50 207 50 251 61M151 61C194 55 228 55 287 61M180 61C216 59 256 59 321 61" className={`guide-drawing__strand guide-drawing__strand--${row}`} />
            </g>
          ))}
          <circle cx="54" cy="61" r="8" className="guide-drawing__dot" />
          <circle cx="54" cy="119" r="8" className="guide-drawing__dot guide-drawing__dot--warm" />
          <circle cx="54" cy="177" r="8" className="guide-drawing__dot" />
        </g>
      )}
      {type === "length" && (
        <g className="guide-drawing">
          <path d="M133 74c0-38 30-58 67-58s67 20 67 58v28c0 17 13 24 21 35l-5 13h-28v74H145v-74h-28l-5-13c8-11 21-18 21-35V74Z" className="guide-drawing__head" />
          <path d="M139 76c-10 47-4 79 12 101M261 76c10 47 4 79-12 101" className="guide-drawing__hair" />
          <path d="M145 134h-26M274 134h28M145 172h-26M274 172h28M145 210h-26M274 210h28" className="guide-drawing__measure" />
          <path d="M105 134v76M315 134v76" className="guide-drawing__measure guide-drawing__measure--dashed" />
          <circle cx="210" cy="44" r="7" className="guide-drawing__dot" />
        </g>
      )}
      {type === "fit" && (
        <g className="guide-drawing">
          <path d="M201 48c-48 0-86 35-86 85 0 39 28 70 62 82 8 3 16-1 19-9l5-14 5 14c3 8 11 12 19 9 34-12 62-43 62-82 0-50-38-85-86-85Z" className="guide-drawing__head" />
          <path d="M117 122c13-35 43-54 84-54s71 19 84 54" className="guide-drawing__measure guide-drawing__measure--dashed" />
          <path d="M117 122v29M285 122v29M201 48V25" className="guide-drawing__mark" />
          <circle cx="117" cy="122" r="6" className="guide-drawing__dot" />
          <circle cx="285" cy="122" r="6" className="guide-drawing__dot guide-drawing__dot--warm" />
          <path d="M133 182c16 9 36 14 68 14s52-5 68-14" className="guide-drawing__line" />
        </g>
      )}
      {type === "care" && (
        <g className="guide-drawing">
          {[0, 1, 2, 3].map((step) => (
            <g key={step} transform={`translate(${36 + step * 83} 0)`}>
              <rect x="0" y="69" width="66" height="101" rx="20" className={step % 2 ? "guide-drawing__card guide-drawing__card--warm" : "guide-drawing__card"} />
              <circle cx="33" cy="119" r="19" className="guide-drawing__node" />
              <path d={[
                "M23 120c7-13 15-13 21 0M26 126h14",
                "M25 111c0 11 16 11 16 0M25 117c0 11 16 11 16 0M25 123c0 11 16 11 16 0",
                "M24 125l8-13 8 13M27 125v8h10v-8",
                "M33 107v24M23 119h20M26 112l14 14M40 112l-14 14",
              ][step]} className="guide-drawing__mark" />
              <path d="M33 170v25" className="guide-drawing__stem" />
            </g>
          ))}
          <path d="M53 195h294" className="guide-drawing__line" />
        </g>
      )}
    </svg>
  );
}
