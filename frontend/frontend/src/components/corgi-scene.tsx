import type { Mood } from "@/lib/mood";
import type { UpgradeKey } from "@/lib/types";

const FUR = "#E8913A";
const FUR_DARK = "#C97424";
const CREAM = "#FFF3E2";
const INK = "#2B2420";

interface Props {
  mood: Mood;
  upgrades: readonly string[];
  /** Spoken description for screen readers. */
  label: string;
}

const owns = (upgrades: readonly string[], key: UpgradeKey) =>
  upgrades.includes(key);

/**
 * An original, hand-drawn corgi sitting in a field. Everything is plain SVG,
 * so it scales to any screen and needs no image files. The mood changes the
 * face and the ears; owned upgrades add to the scene.
 */
export function CorgiScene({ mood, upgrades, label }: Props) {
  const bigField = owns(upgrades, "large_field");
  const droopy = mood === "peril" || mood === "faint";

  return (
    <svg
      viewBox="0 0 360 280"
      role="img"
      aria-label={label}
      className="h-auto w-full rounded-2xl"
    >
      {/* sky */}
      <rect width="360" height="280" fill={droopy ? "#B9C4CE" : "#BFE3F7"} />
      <circle cx="302" cy="46" r="22" fill={droopy ? "#E4E7EA" : "#FFE27A"} />

      {/* ground: a small patch, or a big rolling field once bought */}
      {bigField ? (
        <>
          <ellipse cx="90" cy="232" rx="190" ry="60" fill="#7CC36B" />
          <ellipse cx="290" cy="240" rx="190" ry="62" fill="#6BB85A" />
          <rect x="0" y="236" width="360" height="44" fill="#5CA84C" />
          {/* tree */}
          <rect x="38" y="118" width="10" height="46" fill="#8A5A2B" />
          <circle cx="43" cy="108" r="28" fill="#4E9F46" />
          {/* flowers */}
          {[
            [70, 232, "#FF8FA3"],
            [306, 228, "#FFD166"],
            [330, 244, "#FF8FA3"],
            [20, 246, "#FFFFFF"],
          ].map(([x, y, color]) => (
            <g key={`${x}-${y}`}>
              <circle cx={x} cy={y} r="5" fill={color as string} />
              <circle cx={x} cy={y} r="2" fill="#F2A33C" />
            </g>
          ))}
        </>
      ) : (
        <>
          <ellipse cx="180" cy="246" rx="172" ry="34" fill="#7CC36B" />
          {/* small fence */}
          {[40, 70, 100, 260, 290, 320].map((x) => (
            <rect key={x} x={x} y="196" width="8" height="38" rx="2" fill="#C8A06A" />
          ))}
          <rect x="34" y="206" width="80" height="6" fill="#B58A52" />
          <rect x="254" y="206" width="80" height="6" fill="#B58A52" />
        </>
      )}

      {/* chew toy: a little red ball */}
      {owns(upgrades, "chew_toy") && (
        <g>
          <ellipse cx="262" cy="246" rx="18" ry="4" fill="#000" fillOpacity="0.14" />
          <circle cx="262" cy="232" r="14" fill="#E5484D" />
          <path d="M252 226 q10 -8 20 0" stroke="#FFF" strokeOpacity="0.6" strokeWidth="3" fill="none" strokeLinecap="round" />
        </g>
      )}

      {/* treat: a bowl with a bone */}
      {owns(upgrades, "bone_treat") && (
        <g>
          <path d="M82 236 h46 l-6 18 h-34 z" fill="#4C7BD9" />
          <rect x="82" y="231" width="46" height="7" rx="3" fill="#6C97EE" />
          <g fill="#FFF3E2" stroke="#D9C3A0" strokeWidth="1.5">
            <rect x="92" y="222" width="26" height="8" rx="4" />
            <circle cx="92" cy="223" r="5" />
            <circle cx="92" cy="229" r="5" />
            <circle cx="118" cy="223" r="5" />
            <circle cx="118" cy="229" r="5" />
          </g>
        </g>
      )}

      {/* the corgi */}
      <g className={mood === "happy" ? "pip-bounce" : undefined}>
        <ellipse cx="180" cy="251" rx="70" ry="8" fill="#000" fillOpacity="0.15" />

        {/* body and chest */}
        <ellipse cx="180" cy="196" rx="60" ry="54" fill={FUR} />
        <ellipse cx="180" cy="210" rx="34" ry="40" fill={CREAM} />

        {/* front paws */}
        <ellipse cx="154" cy="243" rx="17" ry="10" fill={CREAM} />
        <ellipse cx="206" cy="243" rx="17" ry="10" fill={CREAM} />
        <path d="M148 243 v4 M154 243 v5 M160 243 v4 M200 243 v4 M206 243 v5 M212 243 v4"
          stroke={FUR_DARK} strokeWidth="1.6" strokeLinecap="round" opacity="0.5" />

        {/* ears: big and upright when well, drooping when not */}
        <g transform={droopy ? "rotate(-28 140 92)" : undefined}>
          <path d="M128 96 L116 34 L164 66 Z" fill={FUR} stroke={FUR} strokeWidth="8" strokeLinejoin="round" />
          <path d="M134 86 L126 52 L154 70 Z" fill="#F4B6A6" />
        </g>
        <g transform={droopy ? "rotate(28 220 92)" : undefined}>
          <path d="M232 96 L244 34 L196 66 Z" fill={FUR} stroke={FUR} strokeWidth="8" strokeLinejoin="round" />
          <path d="M226 86 L234 52 L206 70 Z" fill="#F4B6A6" />
        </g>

        {/* head */}
        <ellipse cx="180" cy="112" rx="54" ry="46" fill={FUR} />
        <ellipse cx="180" cy="100" rx="11" ry="30" fill={CREAM} />
        <ellipse cx="180" cy="134" rx="30" ry="22" fill={CREAM} />

        {/* eyes */}
        {mood === "faint" ? (
          <g stroke={INK} strokeWidth="3.5" strokeLinecap="round" fill="none">
            <path d="M153 108 q7 5 14 0" />
            <path d="M193 108 q7 5 14 0" />
          </g>
        ) : (
          <g fill={INK}>
            <ellipse cx="160" cy="108" rx={mood === "peril" ? 6.5 : 5} ry={mood === "peril" ? 8 : 6.5} />
            <ellipse cx="200" cy="108" rx={mood === "peril" ? 6.5 : 5} ry={mood === "peril" ? 8 : 6.5} />
            <circle cx="162" cy="105" r="2" fill="#FFFFFF" />
            <circle cx="202" cy="105" r="2" fill="#FFFFFF" />
          </g>
        )}

        {/* worried brows */}
        {mood === "peril" && (
          <g stroke={INK} strokeWidth="3" strokeLinecap="round">
            <path d="M150 92 L168 87" />
            <path d="M210 92 L192 87" />
          </g>
        )}

        {/* nose */}
        <ellipse cx="180" cy="123" rx="9" ry="6" fill={INK} />

        {/* mouth */}
        {mood === "happy" && (
          <g>
            <path d="M166 133 Q180 150 194 133 Q180 138 166 133 Z" fill="#7A2E2E" />
            <ellipse cx="180" cy="143" rx="6" ry="4" fill="#F28B9A" />
          </g>
        )}
        {mood === "okay" && (
          <path d="M170 134 Q180 140 190 134" stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" />
        )}
        {(mood === "peril" || mood === "faint") && (
          <path d="M170 142 Q180 132 190 142" stroke={INK} strokeWidth="3" fill="none" strokeLinecap="round" />
        )}

        {/* sweat drop */}
        {mood === "peril" && (
          <path d="M222 80 q7 10 0 16 q-7 -6 0 -16 Z" fill="#7FC8F8" stroke="#4FA8E0" strokeWidth="1.5" />
        )}

        {/* sleepy z's */}
        {mood === "faint" && (
          <g fill={INK} fontFamily="sans-serif" fontWeight="700">
            <text x="226" y="82" fontSize="18">z</text>
            <text x="240" y="66" fontSize="14">z</text>
          </g>
        )}
      </g>
    </svg>
  );
}
