import React from 'react';

interface Props {
  variant?: 'hero' | 'workspace';
}

export const ClassicAmbientBackground: React.FC<Props> = ({ variant = 'workspace' }) => {
  const isHero = variant === 'hero';

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 overflow-hidden select-none"
    >
      {/* Subtle architectural hairline grid */}
      <div
        className="absolute inset-0"
        style={{
          backgroundImage:
            'radial-gradient(rgba(143, 100, 58, 0.12) 1px, transparent 1px)',
          backgroundSize: isHero ? '28px 28px' : '34px 34px',
          opacity: isHero ? 0.65 : 0.4,
        }}
      />

      {/* Slow drifting Natural Oak & Obsidian ambient glows */}
      <div
        className="animate-ambient-a absolute -top-28 -left-24 rounded-full blur-3xl"
        style={{
          width: isHero ? '36rem' : '32rem',
          height: isHero ? '36rem' : '32rem',
          background:
            'radial-gradient(circle, rgba(196, 154, 108, 0.30) 0%, rgba(196, 154, 108, 0.08) 55%, transparent 75%)',
        }}
      />

      <div
        className="animate-ambient-b absolute -bottom-32 -right-24 rounded-full blur-3xl"
        style={{
          width: isHero ? '38rem' : '34rem',
          height: isHero ? '38rem' : '34rem',
          background:
            'radial-gradient(circle, rgba(22, 21, 19, 0.11) 0%, rgba(176, 130, 84, 0.16) 50%, transparent 75%)',
        }}
      />

      {/* Classic sculptural flowing Bezier silk-ribbons (Obsidian + Natural Oak) */}
      <svg
        className="animate-ribbon-a absolute -top-12 left-[-8%] w-[116%] h-[120%]"
        viewBox="0 0 1440 720"
        fill="none"
        preserveAspectRatio="none"
      >
        <defs>
          <linearGradient id={`oak-ribbon-${variant}`} x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#C49A6C" stopOpacity={isHero ? '0.26' : '0.16'} />
            <stop offset="50%" stopColor="#8F643A" stopOpacity={isHero ? '0.16' : '0.10'} />
            <stop offset="100%" stopColor="#D4B694" stopOpacity={isHero ? '0.22' : '0.12'} />
          </linearGradient>
          <linearGradient id={`obsidian-ribbon-${variant}`} x1="100%" y1="0%" x2="0%" y2="100%">
            <stop offset="0%" stopColor="#161513" stopOpacity={isHero ? '0.11' : '0.07'} />
            <stop offset="55%" stopColor="#302C28" stopOpacity={isHero ? '0.07' : '0.04'} />
            <stop offset="100%" stopColor="#B08254" stopOpacity={isHero ? '0.14' : '0.08'} />
          </linearGradient>
        </defs>

        <path
          d="M-80 460 C 260 220, 560 580, 920 340 C 1180 170, 1340 240, 1520 140"
          stroke={`url(#oak-ribbon-${variant})`}
          strokeWidth={isHero ? '2.2' : '1.6'}
          fill="none"
        />
        <path
          d="M-80 495 C 280 265, 580 615, 945 380 C 1200 215, 1350 285, 1520 185"
          stroke={`url(#obsidian-ribbon-${variant})`}
          strokeWidth={isHero ? '1.6' : '1.2'}
          fill="none"
        />
        <path
          d="M-60 210 C 310 40, 620 340, 980 150 C 1220 25, 1380 110, 1520 60"
          stroke={`url(#oak-ribbon-${variant})`}
          strokeWidth={isHero ? '1.4' : '1.1'}
          fill="none"
        />
      </svg>

      <svg
        className="animate-ribbon-b absolute -bottom-16 left-[-6%] w-[112%] h-[110%]"
        viewBox="0 0 1440 720"
        fill="none"
        preserveAspectRatio="none"
      >
        <path
          d="M-60 610 C 320 420, 680 690, 1060 490 C 1270 380, 1410 440, 1540 350"
          stroke="#B08254"
          strokeOpacity={isHero ? '0.18' : '0.11'}
          strokeWidth={isHero ? '1.8' : '1.3'}
          fill="none"
        />
        <path
          d="M-60 645 C 340 465, 700 720, 1085 525 C 1295 420, 1425 475, 1540 390"
          stroke="#161513"
          strokeOpacity={isHero ? '0.09' : '0.05'}
          strokeWidth="1.2"
          fill="none"
        />
      </svg>
    </div>
  );
};
