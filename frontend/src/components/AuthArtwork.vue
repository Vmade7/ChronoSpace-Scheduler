<template>
  <svg class="auth-art" viewBox="0 0 620 620" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <defs>
      <linearGradient id="artBg" x1="70" y1="40" x2="560" y2="580" gradientUnits="userSpaceOnUse">
        <stop stop-color="#1b2b46" />
        <stop offset="1" stop-color="#101a2c" />
      </linearGradient>
      <linearGradient id="artOrange" x1="350" y1="80" x2="540" y2="300" gradientUnits="userSpaceOnUse">
        <stop stop-color="#ffb15c" />
        <stop offset="1" stop-color="#e57714" />
      </linearGradient>
      <filter id="softGlow" x="-40%" y="-40%" width="180%" height="180%">
        <feGaussianBlur stdDeviation="18" result="blur" />
        <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
      </filter>
    </defs>

    <rect x="36" y="24" width="548" height="548" rx="42" fill="url(#artBg)" />
    <circle cx="488" cy="122" r="86" fill="#f59e0b" opacity=".13" filter="url(#softGlow)" />
    <circle cx="120" cy="455" r="72" fill="#38bdf8" opacity=".1" filter="url(#softGlow)" />

    <!-- orbit / time-space lines -->
    <g opacity=".42" stroke="#9fb4d0" stroke-width="1.4">
      <circle cx="310" cy="300" r="188" stroke-dasharray="3 12" />
      <circle cx="310" cy="300" r="118" stroke-dasharray="2 9" />
      <path d="M75 250C150 198 220 174 310 174C400 174 470 198 545 250" stroke-dasharray="5 8" />
      <path d="M98 390C184 455 417 476 527 377" stroke-dasharray="4 9" />
    </g>

    <!-- stars and doodles -->
    <g fill="#ffd18a">
      <path d="M110 170l6 18 18 6-18 6-6 18-6-18-18-6 18-6 6-18Z" />
      <path d="M530 382l4 12 12 4-12 4-4 12-4-12-12-4 12-4 4-12Z" opacity=".8" />
      <circle cx="458" cy="220" r="4" />
      <circle cx="163" cy="324" r="3.5" opacity=".8" />
      <circle cx="520" cy="470" r="3" opacity=".8" />
    </g>
    <g stroke="#94a3b8" stroke-width="1.6" opacity=".5">
      <path d="M120 108c22-18 42-14 56 2" stroke-linecap="round" />
      <path d="M474 488c18 2 30 9 38 22" stroke-linecap="round" />
      <path d="M92 352l18-10M102 342l-10 18" stroke-linecap="round" />
    </g>

    <!-- clock -->
    <g transform="translate(412 118)">
      <circle cx="0" cy="0" r="58" fill="#f8f1e3" stroke="#f5a623" stroke-width="7" />
      <circle cx="0" cy="0" r="48" stroke="#e7ddc9" stroke-width="1.5" stroke-dasharray="2 7" />
      <path d="M0-4V-31M0-4L22 12" stroke="#22314c" stroke-width="5" stroke-linecap="round" />
      <circle cx="0" cy="0" r="5" fill="#e57714" />
      <path d="M50-48l10-10M59-49l-9-9" stroke="#f8f1e3" stroke-width="3" stroke-linecap="round" />
    </g>

    <!-- calendar -->
    <g transform="translate(88 400)">
      <rect x="0" y="0" width="104" height="94" rx="13" fill="#f8f1e3" stroke="#f5a623" stroke-width="5" />
      <path d="M0 30h104" stroke="#f5a623" stroke-width="4" />
      <path d="M24-10v22M80-10v22" stroke="#22314c" stroke-width="6" stroke-linecap="round" />
      <g fill="#c8bda9">
        <rect x="18" y="46" width="14" height="10" rx="3" /><rect x="45" y="46" width="14" height="10" rx="3" /><rect x="72" y="46" width="14" height="10" rx="3" />
        <rect x="18" y="64" width="14" height="10" rx="3" /><rect x="45" y="64" width="14" height="10" rx="3" /><rect x="72" y="64" width="14" height="10" rx="3" />
      </g>
      <path d="M45 18h14" stroke="#e57714" stroke-width="4" stroke-linecap="round" />
    </g>

    <!-- campus building -->
    <g transform="translate(228 360)" stroke="#d7e1ee" stroke-width="2.2">
      <path d="M0 88V35L42 8l42 27v53" fill="#18263d" />
      <path d="M84 88V35L126 8l42 27v53" fill="#1b2b46" />
      <path d="M0 88h168" stroke="#f5a623" stroke-width="4" stroke-linecap="round" />
      <path d="M42 8v80M126 8v80" opacity=".5" />
      <g fill="#f5a623" opacity=".9">
        <rect x="16" y="44" width="14" height="14" rx="3" /><rect x="52" y="44" width="14" height="14" rx="3" />
        <rect x="100" y="44" width="14" height="14" rx="3" /><rect x="136" y="44" width="14" height="14" rx="3" />
      </g>
      <path d="M74 88V67a10 10 0 0 1 20 0v21" fill="#0f1b2d" stroke="#f5a623" stroke-width="2" />
    </g>

    <!-- little chibi student -->
    <g transform="translate(300 245)">
      <circle cx="0" cy="0" r="38" fill="#f3c7a5" stroke="#22314c" stroke-width="2.5" />
      <path d="M-40-8c-2-30 18-48 42-48 27 0 42 18 38 47-12-2-21-10-26-20-10 14-27 20-54 21Z" fill="#273754" />
      <path d="M-31-4c6-4 13-4 19 0M12-4c6-4 13-4 19 0" stroke="#273754" stroke-width="3" stroke-linecap="round" />
      <circle cx="-21" cy="8" r="3.2" fill="#273754" /><circle cx="21" cy="8" r="3.2" fill="#273754" />
      <path d="M-8 19c5 5 11 5 16 0" stroke="#c26b4e" stroke-width="2.6" stroke-linecap="round" />
      <path d="M-29 32c8 10 18 14 29 14 12 0 22-4 29-14l16 40c-12 13-27 19-45 19-18 0-33-6-45-19l16-40Z" fill="#f5a623" stroke="#22314c" stroke-width="2.5" />
      <path d="M-13 42v24M13 42v24" stroke="#d97706" stroke-width="2" />
      <rect x="24" y="62" width="34" height="26" rx="5" fill="#f8f1e3" stroke="#22314c" stroke-width="2.5" transform="rotate(-12 24 62)" />
      <path d="M31 70h19M31 77h13" stroke="#e57714" stroke-width="2" stroke-linecap="round" transform="rotate(-12 24 62)" />
    </g>

    <!-- pin / paths -->
    <g transform="translate(500 300)">
      <path d="M0 30c0-18 14-30 30-30s30 12 30 30c0 23-30 47-30 47S0 53 0 30Z" fill="#f8f1e3" stroke="#f5a623" stroke-width="4" />
      <circle cx="30" cy="29" r="9" fill="#f5a623" />
    </g>
    <path d="M474 345c-32 14-53 17-84 9" stroke="#f5a623" stroke-width="3" stroke-linecap="round" stroke-dasharray="2 8" opacity=".8" />

    <!-- floor/space grid -->
    <g opacity=".12" stroke="#cbd8e8" stroke-width="1">
      <path d="M80 520h460M80 548h460M80 576h460" />
      <path d="M120 500v98M200 500v98M280 500v98M360 500v98M440 500v98M520 500v98" />
    </g>
  </svg>
</template>

<style scoped>
.auth-art {
  width: 100%;
  height: auto;
  display: block;
  animation: art-float 7s ease-in-out infinite;
}
@keyframes art-float {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}
</style>
