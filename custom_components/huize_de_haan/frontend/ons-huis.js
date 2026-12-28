// Ons huis: het dashboard van Huize de Haan. Leest en bedient Home Assistant.
const I={"radio":"M20,6A2,2 0 0,1 22,8V20A2,2 0 0,1 20,22H4A2,2 0 0,1 2,20V8C2,7.15 2.53,6.42 3.28,6.13L15.71,1L16.47,2.83L8.83,6H20M20,8H4V12H16V10H18V12H20V8M7,14A3,3 0 0,0 4,17A3,3 0 0,0 7,20A3,3 0 0,0 10,17A3,3 0 0,0 7,14Z","stop":"M18,18H6V6H18V18Z","zon": "M11.45,2V5.55L15,3.77L11.45,2M10.45,8L8,10.46L11.75,11.71L10.45,8M2,11.45L3.77,15L5.55,11.45H2M10,2H2V10C2.57,10.17 3.17,10.25 3.77,10.25C7.35,10.26 10.26,7.35 10.27,3.75C10.26,3.16 10.17,2.57 10,2M17,22V16H14L19,7V13H22L17,22Z", "huis": "M12 3L2 12H5V20H19V12H22L12 3M11.5 18V14H9L12.5 7V11H15L11.5 18Z", "net": "M8.28,5.45L6.5,4.55L7.76,2H16.23L17.5,4.55L15.72,5.44L15,4H9L8.28,5.45M18.62,8H14.09L13.3,5H10.7L9.91,8H5.38L4.1,10.55L5.89,11.44L6.62,10H17.38L18.1,11.45L19.89,10.56L18.62,8M17.77,22H15.7L15.46,21.1L12,15.9L8.53,21.1L8.3,22H6.23L9.12,11H11.19L10.83,12.35L12,14.1L13.16,12.35L12.81,11H14.88L17.77,22M11.4,15L10.5,13.65L9.32,18.13L11.4,15M14.68,18.12L13.5,13.64L12.6,15L14.68,18.12Z", "buiten": "M15 13V5A3 3 0 0 0 9 5V13A5 5 0 1 0 15 13M12 4A1 1 0 0 1 13 5V8H11V5A1 1 0 0 1 12 4Z", "gas": "M17.66 11.2C17.43 10.9 17.15 10.64 16.89 10.38C16.22 9.78 15.46 9.35 14.82 8.72C13.33 7.26 13 4.85 13.95 3C13 3.23 12.17 3.75 11.46 4.32C8.87 6.4 7.85 10.07 9.07 13.22C9.11 13.32 9.15 13.42 9.15 13.55C9.15 13.77 9 13.97 8.8 14.05C8.57 14.15 8.33 14.09 8.14 13.93C8.08 13.88 8.04 13.83 8 13.76C6.87 12.33 6.69 10.28 7.45 8.64C5.78 10 4.87 12.3 5 14.47C5.06 14.97 5.12 15.47 5.29 15.97C5.43 16.57 5.7 17.17 6 17.7C7.08 19.43 8.95 20.67 10.96 20.92C13.1 21.19 15.39 20.8 17.03 19.32C18.86 17.66 19.5 15 18.56 12.72L18.43 12.46C18.22 12 17.66 11.2 17.66 11.2M14.5 17.5C14.22 17.74 13.76 18 13.4 18.1C12.28 18.5 11.16 17.94 10.5 17.28C11.69 17 12.4 16.12 12.61 15.23C12.78 14.43 12.46 13.77 12.33 13C12.21 12.26 12.23 11.63 12.5 10.94C12.69 11.32 12.89 11.7 13.13 12C13.9 13 15.11 13.44 15.37 14.8C15.41 14.94 15.43 15.08 15.43 15.23C15.46 16.05 15.1 16.95 14.5 17.5H14.5Z", "weer": "M9,12C9.53,12.14 9.85,12.69 9.71,13.22L8.41,18.05C8.27,18.59 7.72,18.9 7.19,18.76C6.65,18.62 6.34,18.07 6.5,17.54L7.78,12.71C7.92,12.17 8.47,11.86 9,12M13,12C13.53,12.14 13.85,12.69 13.71,13.22L11.64,20.95C11.5,21.5 10.95,21.8 10.41,21.66C9.88,21.5 9.56,20.97 9.7,20.43L11.78,12.71C11.92,12.17 12.47,11.86 13,12M17,12C17.53,12.14 17.85,12.69 17.71,13.22L16.41,18.05C16.27,18.59 15.72,18.9 15.19,18.76C14.65,18.62 14.34,18.07 14.5,17.54L15.78,12.71C15.92,12.17 16.47,11.86 17,12M17,10V9A5,5 0 0,0 12,4C9.5,4 7.45,5.82 7.06,8.19C6.73,8.07 6.37,8 6,8A3,3 0 0,0 3,11C3,12.11 3.6,13.08 4.5,13.6V13.59C5,13.87 5.14,14.5 4.87,14.96C4.59,15.43 4,15.6 3.5,15.32V15.33C2,14.47 1,12.85 1,11A5,5 0 0,1 6,6C7,3.65 9.3,2 12,2C15.43,2 18.24,4.66 18.5,8.03L19,8A4,4 0 0,1 23,12C23,13.5 22.2,14.77 21,15.46V15.46C20.5,15.73 19.91,15.57 19.63,15.09C19.36,14.61 19.5,14 20,13.72V13.73C20.6,13.39 21,12.74 21,12A2,2 0 0,0 19,10H17Z", "therm": "M16.95,16.95L14.83,14.83C15.55,14.1 16,13.1 16,12C16,11.26 15.79,10.57 15.43,10L17.6,7.81C18.5,9 19,10.43 19,12C19,13.93 18.22,15.68 16.95,16.95M12,5C13.57,5 15,5.5 16.19,6.4L14,8.56C13.43,8.21 12.74,8 12,8A4,4 0 0,0 8,12C8,13.1 8.45,14.1 9.17,14.83L7.05,16.95C5.78,15.68 5,13.93 5,12A7,7 0 0,1 12,5M12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12C22,6.47 17.5,2 12,2Z", "lamp": "M12,2A7,7 0 0,0 5,9C5,11.38 6.19,13.47 8,14.74V17A1,1 0 0,0 9,18H15A1,1 0 0,0 16,17V14.74C17.81,13.47 19,11.38 19,9A7,7 0 0,0 12,2M9,21A1,1 0 0,0 10,22H14A1,1 0 0,0 15,21V20H9V21Z", "vlamp": "M15,2L17,9H7L9,2M11,10H13V20H16V22H8V20H11V10Z", "blamp": "M16 5L15 2H13L12 5L6 8H8L8.6 11H4V7H2V17H4V13H9L10 18L12 20L13 22H15L16 20L18 18L20 8H22M16.16 17H11.84L10 8H18Z", "vaat": "M18,2H6A2,2 0 0,0 4,4V20A2,2 0 0,0 6,22H18A2,2 0 0,0 20,20V4A2,2 0 0,0 18,2M10,4A1,1 0 0,1 11,5A1,1 0 0,1 10,6A1,1 0 0,1 9,5A1,1 0 0,1 10,4M7,4A1,1 0 0,1 8,5A1,1 0 0,1 7,6A1,1 0 0,1 6,5A1,1 0 0,1 7,4M18,20H6V8H18V20M14.67,15.33C14.69,16.03 14.41,16.71 13.91,17.21C12.86,18.26 11.15,18.27 10.09,17.21C9.59,16.71 9.31,16.03 9.33,15.33C9.4,14.62 9.63,13.94 10,13.33C10.37,12.5 10.81,11.73 11.33,11L12,10C13.79,12.59 14.67,14.36 14.67,15.33", "was": "M14.83,11.17C16.39,12.73 16.39,15.27 14.83,16.83C13.27,18.39 10.73,18.39 9.17,16.83L14.83,11.17M6,2H18A2,2 0 0,1 20,4V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V4A2,2 0 0,1 6,2M7,4A1,1 0 0,0 6,5A1,1 0 0,0 7,6A1,1 0 0,0 8,5A1,1 0 0,0 7,4M10,4A1,1 0 0,0 9,5A1,1 0 0,0 10,6A1,1 0 0,0 11,5A1,1 0 0,0 10,4M12,8A6,6 0 0,0 6,14A6,6 0 0,0 12,20A6,6 0 0,0 18,14A6,6 0 0,0 12,8Z", "droog": "M6,2H18A2,2 0 0,1 20,4V20A2,2 0 0,1 18,22H6A2,2 0 0,1 4,20V4A2,2 0 0,1 6,2M7,4A1,1 0 0,0 6,5A1,1 0 0,0 7,6A1,1 0 0,0 8,5A1,1 0 0,0 7,4M10,4A1,1 0 0,0 9,5A1,1 0 0,0 10,6A1,1 0 0,0 11,5A1,1 0 0,0 10,4M12,8A6,6 0 0,0 6,14A6,6 0 0,0 12,20A6,6 0 0,0 18,14A6,6 0 0,0 12,8M8.11,10.5H10C9.76,11.88 10,12.67 10.58,13.29C11.68,14.36 12.16,15.71 11.89,17.5H10C10.24,16.12 10,15.33 9.42,14.71C8.32,13.64 7.85,12.29 8.11,10.5M12.11,10.5H14C13.76,11.88 14,12.67 14.58,13.29C15.68,14.36 16.16,15.71 15.89,17.5H14C14.24,16.12 14,15.33 13.42,14.71C12.32,13.64 11.85,12.29 12.11,10.5Z", "bak": "M9,3V4H4V6H5V19A2,2 0 0,0 7,21H17A2,2 0 0,0 19,19V6H20V4H15V3H9M9,8H11V17H9V8M13,8H15V17H13V8Z", "thuis": "M12,3L2,12H5V20H19V12H22L12,3M12,8.75A2.25,2.25 0 0,1 14.25,11A2.25,2.25 0 0,1 12,13.25A2.25,2.25 0 0,1 9.75,11A2.25,2.25 0 0,1 12,8.75M12,15C13.5,15 16.5,15.75 16.5,17.25V18H7.5V17.25C7.5,15.75 10.5,15 12,15Z", "home": "M10,20V14H14V20H19V12H22L12,3L2,12H5V20H10Z", "ketel": "M8 2C6.89 2 6 2.89 6 4V16C6 17.11 6.89 18 8 18H9V20H6V22H9C10.11 22 11 21.11 11 20V18H13V20C13 21.11 13.89 22 15 22H18V20H15V18H16C17.11 18 18 17.11 18 16V4C18 2.89 17.11 2 16 2H8M12 4.97A2 2 0 0 1 14 6.97A2 2 0 0 1 12 8.97A2 2 0 0 1 10 6.97A2 2 0 0 1 12 4.97M10 14.5H14V16H10V14.5Z", "klus": "M20,12A8,8 0 0,1 12,20A8,8 0 0,1 4,12A8,8 0 0,1 12,4C12.76,4 13.5,4.11 14.2,4.31L15.77,2.74C14.61,2.26 13.34,2 12,2A10,10 0 0,0 2,12A10,10 0 0,0 12,22A10,10 0 0,0 22,12M7.91,10.08L6.5,11.5L11,16L21,6L19.59,4.58L11,13.17L7.91,10.08Z", "klok": "M12,20A8,8 0 0,0 20,12A8,8 0 0,0 12,4A8,8 0 0,0 4,12A8,8 0 0,0 12,20M12,2A10,10 0 0,1 22,12A10,10 0 0,1 12,22C6.47,22 2,17.5 2,12A10,10 0 0,1 12,2M12.5,7V12.25L17,14.92L16.25,16.15L11,13V7H12.5Z", "blad": "M17,8C8,10 5.9,16.17 3.82,21.34L5.71,22L6.66,19.7C7.14,19.87 7.64,20 8,20C19,20 22,3 22,3C21,5 14,5.25 9,6.25C4,7.25 2,11.5 2,13.5C2,15.5 3.75,17.25 3.75,17.25C7,8 17,8 17,8Z", "kook": "M12.5,1.5C10.73,1.5 9.17,2.67 8.67,4.37C8.14,4.13 7.58,4 7,4A4,4 0 0,0 3,8C3,9.82 4.24,11.41 6,11.87V19H19V11.87C20.76,11.41 22,9.82 22,8A4,4 0 0,0 18,4C17.42,4 16.86,4.13 16.33,4.37C15.83,2.67 14.27,1.5 12.5,1.5M12,10.5H13V17.5H12V10.5M9,12.5H10V17.5H9V12.5M15,12.5H16V17.5H15V12.5M6,20V21A1,1 0 0,0 7,22H18A1,1 0 0,0 19,21V20H6Z", "terug": "M20,11V13H8L13.5,18.5L12.08,19.92L4.16,12L12.08,4.08L13.5,5.5L8,11H20Z", "wekker": "M12,20A7,7 0 0,1 5,13A7,7 0 0,1 12,6A7,7 0 0,1 19,13A7,7 0 0,1 12,20M19.03,7.39L20.45,5.97C20,5.46 19.55,5 19.04,4.56L17.62,6C16.07,4.74 14.12,4 12,4A9,9 0 0,0 3,13A9,9 0 0,0 12,22C17,22 21,17.97 21,13C21,10.88 20.26,8.93 19.03,7.39M11,14H13V8H11M15,1H9V3H15V1Z", "zoek": "M9.5,3A6.5,6.5 0 0,1 16,9.5C16,11.11 15.41,12.59 14.44,13.73L14.71,14H15.5L20.5,19L19,20.5L14,15.5V14.71L13.73,14.44C12.59,15.41 11.11,16 9.5,16A6.5,6.5 0 0,1 3,9.5A6.5,6.5 0 0,1 9.5,3M9.5,5C7,5 5,7 5,9.5C5,12 7,14 9.5,14C12,14 14,12 14,9.5C14,7 12,5 9.5,5Z", "wissel": "M21,9L17,5V8H10V10H17V13M7,11L3,15L7,19V16H14V14H7V11Z", "zonnig": "M3.55 19.09L4.96 20.5L6.76 18.71L5.34 17.29M12 6C8.69 6 6 8.69 6 12S8.69 18 12 18 18 15.31 18 12C18 8.68 15.31 6 12 6M20 13H23V11H20M17.24 18.71L19.04 20.5L20.45 19.09L18.66 17.29M20.45 5L19.04 3.6L17.24 5.39L18.66 6.81M13 1H11V4H13M6.76 5.39L4.96 3.6L3.55 5L5.34 6.81L6.76 5.39M1 13H4V11H1M13 20H11V23H13"};
Object.assign(I,{menu:"M3,6H21V8H3V6M3,11H21V13H3V11M3,16H21V18H3V16Z",kar:"M17,18A2,2 0 0,1 19,20A2,2 0 0,1 17,22C15.89,22 15,21.1 15,20C15,18.89 15.89,18 17,18M1,2H4.27L5.21,4H20A1,1 0 0,1 21,5C21,5.17 20.95,5.34 20.88,5.5L17.3,11.97C16.96,12.58 16.3,13 15.55,13H8.1L7.2,14.63L7.17,14.75A0.25,0.25 0 0,0 7.42,15H19V17H7C5.89,17 5,16.1 5,15C5,14.65 5.09,14.32 5.24,14.04L6.6,11.59L3,4H1V2M7,18A2,2 0 0,1 9,20A2,2 0 0,1 7,22C5.89,22 5,21.1 5,20C5,18.89 5.89,18 7,18Z"});
const CSS=`
:host{display:block;height:100vh;height:100dvh;overflow:auto;background:#081b30;color:#eaf2fb;font:16px/1.5 Figtree,system-ui,sans-serif;--geel:#ffd15c;--blauw:#4db5ff;--groen:#4fd8a5;--t:#eaf2fb;--m:#a9bfd6;-webkit-text-size-adjust:100%}
:host([paars]){background:#2b0e17}
*{box-sizing:border-box;min-width:0}
button{font:inherit;color:inherit;border:0;background:none;cursor:pointer;touch-action:manipulation;-webkit-tap-highlight-color:transparent}
button:focus-visible,input:focus-visible{outline:2px solid #fff;outline-offset:2px}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
main{min-height:100%;display:grid;align-items:center;padding:0}

.maat{container-type:inline-size}
.sch{--u:1cqw;aspect-ratio:1024/600;display:grid;grid-template:auto minmax(0,1fr)/48fr 47fr;gap:calc(1.2*var(--u)) calc(1.8*var(--u));padding:calc(1.5*var(--u)) calc(2.2*var(--u)) calc(1.8*var(--u));background:linear-gradient(165deg,#0a2038,#0c3154 60%,#0a2744);color:var(--t);border-radius:6px;overflow:hidden;font-size:calc(1.5*var(--u));line-height:1.25}
.top{grid-column:1/-1;display:flex;align-items:center;justify-content:space-between;gap:var(--u)}
.top b{font-weight:600;font-size:calc(2.5*var(--u));font-variant-numeric:tabular-nums}
nav{display:flex;gap:calc(.6*var(--u))}
nav button{display:flex;align-items:center;gap:calc(.5*var(--u));padding:0 calc(1.1*var(--u));height:calc(4.4*var(--u));border-radius:9em;background:#ffffff12;font-weight:500;white-space:nowrap}
nav button[aria-pressed=true]{background:var(--t);color:#0b2947}
svg.i{width:1.45em;height:1.45em;fill:currentColor;flex:none}
.links{display:grid;grid-template-rows:minmax(0,1fr) auto;gap:calc(1.2*var(--u))}
.beeld{position:relative;border-radius:calc(1.3*var(--u));overflow:hidden;isolation:isolate;background:#14243a}
.beeld img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .5s}
.beeld img.l{mix-blend-mode:screen}
.chip{position:absolute;transform:translate(-50%,-50%);padding:.35em .8em;border-radius:9em;background:#071a30d9;font-size:calc(1.4*var(--u));font-weight:500;white-space:nowrap;font-variant-numeric:tabular-nums}
#c-net{transform:none}.chip em{font-style:normal;color:var(--geel)}
.punt{padding:0;position:absolute;width:calc(5*var(--u));height:calc(5*var(--u));transform:translate(-50%,-50%);border-radius:50%;display:grid;place-items:center}
.punt::after{content:"";width:34%;height:34%;border-radius:50%;border:2px solid #fff;background:#071a3099;box-shadow:0 0 0 2px #071a3066}
.punt[aria-pressed=true]::after{background:var(--geel)}
.kant{position:absolute;right:calc(1*var(--u));bottom:calc(1*var(--u));display:flex;background:#071a30d9;border-radius:9em;padding:calc(.3*var(--u))}
.kant button{padding:0 calc(1.2*var(--u));height:calc(3.6*var(--u));border-radius:9em;font-weight:500}
.kant [aria-pressed=true]{background:var(--t);color:#0b2947}
.k{background:#ffffff14;border-radius:calc(1.2*var(--u))}
.lijst{padding:calc(.5*var(--u)) calc(1.5*var(--u))}
.rij{display:flex;align-items:center;gap:calc(1.1*var(--u));min-height:calc(3.7*var(--u))}
.rij>span:last-child{margin-left:auto;color:var(--m);text-align:right}
.rij svg{color:var(--blauw)}.rij.ok svg,.rij.ok>span:last-child{color:var(--groen)}
.pan{display:grid;gap:calc(1*var(--u));grid-template-columns:repeat(6,minmax(0,1fr));align-content:stretch}
.t{grid-column:span 2;display:flex;align-items:center;gap:calc(1.1*var(--u));padding:calc(.8*var(--u)) calc(1.2*var(--u));text-align:left}
.t.h{grid-column:span 3}.t.v,.g{grid-column:1/-1}
.t svg{width:calc(2.5*var(--u));height:calc(2.5*var(--u));color:var(--c,var(--blauw))}
.t span,.kop span{font-weight:600}.t small,.kop small{display:block;font-size:1em;font-weight:400;color:var(--m);font-variant-numeric:tabular-nums}
.kop{display:flex;align-items:center;gap:calc(1.1*var(--u))}.kop svg{width:calc(2.5*var(--u));height:calc(2.5*var(--u));color:var(--c,var(--blauw))}
.d{grid-column:span 3;padding:calc(1.1*var(--u)) calc(1.2*var(--u));display:grid;gap:calc(.9*var(--u));align-content:space-between}
.pm{display:flex;align-items:center;justify-content:space-between;background:#ffffff14;border-radius:calc(.9*var(--u));font-weight:600;font-variant-numeric:tabular-nums}
.pm button{width:calc(5*var(--u));height:calc(4.4*var(--u));font-size:1.5em}
input[type=range]{appearance:none;-webkit-appearance:none;width:100%;height:calc(4.4*var(--u));margin:0;border-radius:calc(.9*var(--u));background:linear-gradient(90deg,var(--geel) var(--p),#ffffff1c var(--p));cursor:pointer}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:calc(1*var(--u));height:calc(2.8*var(--u));border-radius:9em;background:#0b2947;border:1px solid #fff8;transform:translateX(calc(-.4*var(--u)))}
input[type=range]::-moz-range-thumb{width:calc(.8*var(--u));height:calc(2.6*var(--u));border-radius:9em;background:#0b2947;border:1px solid #fff8}
.g{padding:calc(1.1*var(--u)) calc(1.4*var(--u));display:grid;grid-template-rows:auto minmax(0,1fr) auto;gap:calc(.7*var(--u))}
.g header{display:flex;justify-content:space-between;align-items:baseline;font-weight:600}.g header b{font-size:calc(2.5*var(--u));font-weight:600}
.st{display:flex;align-items:flex-end;gap:3px;min-height:calc(6*var(--u))}.st i{flex:1;border-radius:3px 3px 0 0;background:var(--geel);min-height:2px}.st i.z{background:#ffffff26}.st i.b{background:var(--groen)}.st i.p{background:#6d93b8}
.as{display:flex;justify-content:space-between;color:var(--m);font-size:calc(1.35*var(--u))}
.sw{margin-left:auto;width:calc(5.4*var(--u));height:calc(3*var(--u));border-radius:9em;background:#ffffff2b;padding:calc(.35*var(--u));flex:none;position:relative}
.sw::before{content:"";position:absolute;inset:calc(-.8*var(--u))}
.sw::after{content:"";display:block;height:100%;aspect-ratio:1;border-radius:50%;background:#fff;transition:translate .2s}
.sw[aria-pressed=true]{background:var(--blauw)}.sw[aria-pressed=true]::after{translate:calc(2.4*var(--u)) 0}
.la{grid-column:1/-1;padding:calc(1*var(--u)) calc(1.4*var(--u));display:grid;gap:calc(.8*var(--u));align-content:center}
.kn{grid-column:1/-1;background:var(--t);color:#0b2947;font-weight:600;border-radius:calc(1.2*var(--u));min-height:calc(4.6*var(--u))}
.sch.vol .links{display:none}.sch.vol .pan{grid-column:1/-1;grid-template:auto minmax(0,1fr)/minmax(0,1fr);min-height:0}
.rk{display:flex;align-items:center;gap:calc(1.4*var(--u));min-height:calc(4.6*var(--u))}.rk h2{margin:0;font-size:calc(2.5*var(--u));font-weight:600;line-height:1.1}.rk small{font-size:1em;color:var(--m);margin-left:auto;white-space:nowrap}
.rk button{display:flex;align-items:center;gap:.5em;height:calc(4.6*var(--u));padding:0 calc(1.5*var(--u));border-radius:9em;background:#ffffff1c;font-weight:600;flex:none}
.zoek{margin-left:auto;display:flex;align-items:center;gap:.6em;background:#ffffff1c;border-radius:9em;padding:0 calc(1.5*var(--u));height:calc(4.6*var(--u));width:calc(32*var(--u))}
.zoek input{flex:1;background:none;border:0;color:inherit;font:inherit;font-size:max(16px,1em);outline:none}.zoek:focus-within{outline:2px solid #fff}.zoek input::placeholder{color:var(--m)}
.rs{overflow-y:auto;overscroll-behavior:contain;min-height:0;display:grid;gap:calc(1*var(--u));align-content:start;grid-template-columns:repeat(4,minmax(0,1fr));scrollbar-width:thin;scrollbar-color:#ffffff40 transparent;padding:2px}
.rs.twee{grid-template-columns:repeat(2,minmax(0,1fr))}.rs p{grid-column:1/-1;color:var(--m)}
.rs button{text-align:left;padding:calc(1.3*var(--u)) calc(1.5*var(--u));min-height:calc(9.4*var(--u));display:flex;flex-direction:column;justify-content:space-between;gap:.3em}.rs.twee button{min-height:calc(7*var(--u));justify-content:center}
.rs b{font-weight:600;font-size:calc(1.85*var(--u));line-height:1.2}.rs small{font-size:1em;color:var(--m)}
.kook{display:grid;grid-template-columns:33fr 62fr;gap:calc(1.8*var(--u));min-height:0}
.ing,.stp{overflow-y:auto;overscroll-behavior:contain;min-height:0;scrollbar-width:thin;scrollbar-color:#ffffff40 transparent}.ing{padding:calc(1.2*var(--u)) calc(1.5*var(--u))}
.ing dl{margin:calc(.8*var(--u)) 0 0;display:grid;grid-template-columns:auto minmax(0,1fr);font-size:calc(1.75*var(--u))}.ing dt,.ing dd{margin:0;padding:.42em 0;border-bottom:1px solid #ffffff1c}.ing dt{color:var(--geel);font-weight:600;padding-right:.9em;white-space:nowrap}
.stp ol{margin:0;padding:0;list-style:none}.stp li{display:flex;align-items:center;gap:calc(1.4*var(--u));padding:calc(1.2*var(--u)) 0;border-bottom:1px solid #ffffff1c;font-size:calc(1.95*var(--u));line-height:1.38}.stp li>b{font-size:calc(3*var(--u));font-weight:500;color:var(--m);width:1.4em;flex:none;text-align:center}.stp li span{flex:1}
.stp button{flex:none;display:flex;align-items:center;gap:.4em;height:calc(4.8*var(--u));padding:0 calc(1.4*var(--u));border-radius:9em;background:var(--geel);color:#2b2208;font-weight:600;font-size:calc(1.6*var(--u))}
.wk{display:flex;gap:calc(.8*var(--u))}.wk:empty{display:none}.wk button{display:flex;align-items:center;gap:.5em;height:calc(4.4*var(--u));padding:0 calc(1.2*var(--u));border-radius:9em;background:var(--geel);color:#2b2208;font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}.wk button.ra{background:#ffffff1c;color:inherit}.wk button.ra.speelt{background:var(--blauw);color:#04213a}.paars .wk button.ra{background:#5A2433;color:inherit}.paars .wk button.ra.speelt{background:#E8D3B0;color:#3B1420}.wk button.af{background:var(--groen);color:#06291c}
.tl{display:flex;align-items:center;gap:calc(1.4*var(--u))}
.sch.paars{--t:#F3E6D3;--m:#C6A9A2;--geel:#E8D3B0;--blauw:#E8D3B0;--groen:#E8D3B0;--lijn:#e8d3b040;background:#3B1420;font-family:Jost,Figtree,sans-serif}
.paars h2,.paars .rs b,.paars .naarrec{font-family:"Bodoni Moda",serif}
.paars .k{background:#4A1A28;border-radius:0}.paars nav button,.paars .rk button,.paars .zoek,.paars .pm,.paars .stp button,.paars .wk button{border-radius:0}.mk .wk button{border:0;background:#E8D3B0;color:#3B1420;font-weight:600}
.paars nav button,.paars .rk button{background:#5A2433}.paars nav button[aria-pressed=true],.paars .stp button,.paars .wk button{background:#E8D3B0;color:#3B1420}.paars .zoek{background:#4A1A28}.paars .pm{background:#3B1420}
.paars .ing dt,.paars .ing dd,.paars .stp li{border-color:var(--lijn)}.paars .stp li>b{color:#E8D3B0}
.sch.start{grid-template-rows:minmax(0,1fr)}.start .top{display:none}.sch.start .pan{display:grid;grid-template:minmax(0,1fr)/minmax(0,1fr) calc(32*var(--u));gap:calc(2.8*var(--u))}
.par{display:flex;flex-direction:column;gap:calc(1.6*var(--u));font-size:calc(1.65*var(--u));line-height:1.35}
.par h3{margin:0 0 calc(.8*var(--u));font-size:calc(1.6*var(--u));font-weight:600;color:var(--geel)}
.kl{display:flex;justify-content:space-between;align-items:flex-start;gap:calc(1.4*var(--u))}.kl time{display:block;font:italic 500 calc(8.4*var(--u))/.95 "Bodoni Moda",serif;font-variant-numeric:lining-nums}.kl p{margin:calc(.8*var(--u)) 0 0}
.mk{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:calc(.8*var(--u))}.mk span,.mk button{display:flex;align-items:center;gap:.5em;height:calc(4.4*var(--u));padding:0 calc(1.1*var(--u));border:1px solid var(--lijn);font-size:calc(1.4*var(--u));white-space:nowrap}.mk button{background:#5A2433;font-weight:500}
.twee-k{display:grid;grid-template-columns:1fr 1fr;gap:calc(2.8*var(--u));border-block:1px solid var(--lijn);padding-block:calc(1.5*var(--u))}
.twee-k p{margin:0;display:flex;gap:1em;padding:.18em 0}.twee-k p b{font:500 1.15em "Bodoni Moda",serif;color:var(--geel);width:4em;flex:none}
.vk{display:flex;align-items:center;gap:.7em;padding:0;min-height:calc(3.4*var(--u));text-align:left;width:100%}.vk::before{content:"";width:.95em;height:.95em;border:1.5px solid var(--geel);border-radius:50%;flex:none}.vk[aria-pressed=true]{color:var(--m);text-decoration:line-through}.vk[aria-pressed=true]::before{background:var(--geel)}
.par>p{margin:0}.naarrec{margin-top:auto;display:flex;align-items:center;justify-content:space-between;min-height:calc(5.6*var(--u));padding:0 calc(2.2*var(--u));background:#E8D3B0;color:#3B1420;font-size:calc(2.1*var(--u));font-weight:600}.naarrec svg{transform:scaleX(-1)}
.boog{position:relative;margin:0;border-radius:calc(16*var(--u)) calc(16*var(--u)) 0 0;overflow:hidden;background:#57232F}.boog img{width:100%;height:100%;object-fit:cover;object-position:46% 50%;display:block}.boog figcaption{position:absolute;inset:auto 0 0;padding:calc(1.2*var(--u));text-align:center;background:#3B1420cc;font-size:calc(1.4*var(--u))}
@media(min-width:701px){.mob{display:none}}.start .mk{max-width:calc(42*var(--u))}
nav .ws{padding:0 calc(1.2*var(--u))}
@media(min-width:701px){.tw nav button[aria-pressed=false]{font-size:0;padding:0 calc(1.2*var(--u))}.tw nav svg.i{width:calc(2.1*var(--u));height:calc(2.1*var(--u))}}
@media(max-width:700px){.wk{position:fixed;left:12px;right:12px;bottom:max(12px,env(safe-area-inset-bottom));z-index:9;filter:drop-shadow(0 4px 10px #0008)}
.sch{--u:10px;aspect-ratio:auto;grid-template:none/minmax(0,1fr);border-radius:0;padding:12px 12px 18px}
.top{flex-wrap:wrap}nav{order:3;width:100%;justify-content:space-between}nav{gap:4px}nav button{flex:1 1 auto;flex-direction:column;justify-content:center;gap:2px;height:54px;padding:0 4px;border-radius:14px;font-size:13px}.punt{width:44px;height:44px}
.links{grid-template-rows:auto auto}.beeld{aspect-ratio:16/10}.sch{font-size:15px}.t{min-height:62px}.pan{grid-auto-rows:minmax(62px,auto)}.t{gap:8px;padding:8px 10px}
.sch.start .pan{display:block}.kl{flex-direction:column}.mk{justify-content:flex-start}.twee-k{grid-template-columns:1fr}.naarrec{min-height:56px;margin:6px 0 18px}.vk{min-height:44px}.boog{height:380px}nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))}nav button{font-size:12px}.paars nav{grid-template-columns:repeat(3,minmax(0,1fr))}.sch.vol .pan{display:block}.rk{flex-wrap:wrap;margin-bottom:12px}.rk small{margin-left:0;width:100%;white-space:normal}.zoek{width:100%}.rs{grid-template-columns:1fr 1fr;overflow:visible}.rs.twee{grid-template-columns:1fr}.rs button{min-height:76px}.kook{display:block}.ing,.stp{overflow:visible}.stp{margin-top:14px}.tl{flex-wrap:wrap}.wk{flex-wrap:wrap}.stp li{align-items:flex-start;flex-wrap:wrap}.stp li span{flex:1 1 70%}.stp li button{margin-left:44px}.chip{font-size:13px}.st{height:90px}
}

.maat{width:min(100%,calc(100vh*1.70667));width:min(100%,calc(100dvh*1.70667));margin:auto}
:host([nest]){overflow:hidden}:host([nest]) .erbij,:host([nest]) .zoek,:host([nest]) .kn.stil{display:none}:host([nest]) .kn.half{grid-column:1/-1}
.menu{display:grid;place-items:center;width:calc(4.4*var(--u));height:calc(4.4*var(--u));border-radius:50%;background:#ffffff12;padding:0;flex:none}
.sch.naar{outline:0}.melding{grid-column:1/-1;margin:auto;max-width:44ch;text-align:center;font-size:calc(1.9*var(--u));line-height:1.5}
.kaart{padding:calc(1*var(--u)) calc(1.4*var(--u));display:flex;flex-direction:column;gap:calc(.3*var(--u));min-height:0}
.kaart h3{margin:0;font-size:1em;font-weight:600;display:flex;align-items:center;gap:.6em;min-height:calc(3*var(--u))}.kaart h3 svg{color:var(--c,var(--blauw))}.kaart h3 small{margin-left:auto;font-size:1em;font-weight:400;color:var(--m)}
.rol{overflow-y:auto;overscroll-behavior:contain;min-height:0;scrollbar-width:thin;scrollbar-color:#ffffff40 transparent}
.vk{display:flex;align-items:center;gap:.7em;padding:calc(.35*var(--u)) 0;min-height:calc(3.6*var(--u));text-align:left;width:100%;line-height:1.25}.vk small{font-size:.92em;color:var(--m);margin-left:auto;white-space:nowrap;flex:none}.vk span{flex:0 1 auto;overflow-wrap:anywhere}
.dag{display:flex;gap:1em;margin:0;padding:.28em 0}.dag b{font-weight:600;color:var(--geel);width:5.4em;flex:none}.dag span{overflow-wrap:anywhere}.tw nav button{border-radius:calc(2.2*var(--u))!important}
.leeg{color:var(--m);margin:0}
.erbij{display:flex;gap:calc(.6*var(--u));margin-top:auto}.erbij input{flex:1;height:calc(4.2*var(--u));border:0;border-radius:calc(.9*var(--u));background:#ffffff1c;color:inherit;font:inherit;font-size:max(16px,1em);padding:0 calc(1.1*var(--u))}.erbij input::placeholder{color:var(--m)}.erbij button{width:calc(4.8*var(--u));border-radius:calc(.9*var(--u));background:var(--t);color:#0b2947;font-weight:600;font-size:1.3em}
.pan.thuisp{grid-template-rows:auto minmax(0,1.15fr) minmax(0,1fr)}.thuisp .kaart{grid-column:span 3}.thuisp .kaart.br{grid-column:1/-1}
.t.k small{white-space:normal}.kant{right:auto;left:calc(1*var(--u))}.lbl{position:absolute;left:78%;top:50%;transform:translateY(-50%);padding:.2em .6em;border-radius:9em;background:#071a30d9;font-size:calc(1.25*var(--u));font-weight:500;white-space:nowrap}.kn.half{grid-column:span 4}.kn.half.stil{grid-column:span 2;background:#ffffff1c;color:inherit}.st i.n{background:var(--geel)}.g header small{font-weight:400;color:var(--m);font-size:1em}.weg{opacity:.55}
.paars .erbij button{background:#E8D3B0;color:#3B1420;border-radius:0}.paars .erbij input{border-radius:0}
.par .rol{max-height:calc(17*var(--u))}.par .vk{padding-left:0}
.twee-k .dag{padding:.18em 0}.twee-k .dag b{font:500 1.15em "Bodoni Moda",serif;width:5.6em}
@media(max-width:700px){main{align-items:start}.kant{right:auto;left:8px;bottom:8px}.maat{width:100%}.sch{padding-top:max(12px,var(--safe-area-inset-top,env(safe-area-inset-top)));padding-bottom:max(18px,env(safe-area-inset-bottom));min-height:100dvh;align-content:start}.menu{width:44px;height:44px}.vk{min-height:44px}.kaart{padding:12px 14px}.pan.thuisp{grid-template-rows:none}.thuisp .kaart{grid-column:1/-1}.rol,.par .rol{max-height:none;overflow:visible}.erbij input,.erbij button{height:46px}.erbij button{width:52px}.erbij{margin-top:8px}.dag{padding:6px 0}.g .st{min-height:90px}.t.h,.t{grid-column:span 3}.t.v,.t.br,.d{grid-column:1/-1}nav,.paars nav{grid-template-columns:repeat(3,minmax(0,1fr))}input[type=range]{height:46px}.pm button{height:46px;width:52px}}
:host([glas]){background:#23242c}
.gls{--u:1cqw;--t:#fff;--m:#fffd;--geel:#ffd873;--blauw:#fff;--groen:#9df5cd;position:relative;aspect-ratio:1024/600;overflow:hidden;border-radius:6px;background:#23242c;color:#fff;font-size:calc(1.65*var(--u));line-height:1.25;isolation:isolate}
.gls[hidden]{display:none}
.g-foto{position:absolute;inset:0;z-index:-1;isolation:isolate}
.g-foto img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;object-position:50% 100%;opacity:0;transition:opacity .5s}.g-foto .l{mix-blend-mode:screen}
.g-foto::after{content:"";position:absolute;inset:0;background:linear-gradient(#0a0f1a66,#0a0f1a00 38%)}
.g-waas{display:none}
.gl,.gls .gl{background:linear-gradient(145deg,#ffffff30,#ffffff0d 45%,#ffffff1f),#12182452;-webkit-backdrop-filter:blur(9px) saturate(1.7);backdrop-filter:blur(9px) saturate(1.7);border-radius:calc(2.6*var(--u));box-shadow:inset 0 1px 0 #ffffff8c,inset 1px 0 0 #ffffff40,inset 0 -1px 0 #ffffff2e,inset 0 0 calc(1.6*var(--u)) #ffffff1c,0 calc(.6*var(--u)) calc(2*var(--u)) #0004;text-shadow:0 1px 3px #0009}
.gls.nep .gl{-webkit-backdrop-filter:none;backdrop-filter:none;background:linear-gradient(145deg,#ffffff30,#ffffff0d 45%,#ffffff1f),linear-gradient(#12182452,#12182452),var(--waas) var(--x,0) var(--y,0)/var(--W) var(--H) no-repeat}
.g-klok{position:absolute;left:calc(12.5*var(--u));top:calc(3.4*var(--u));text-shadow:0 2px 12px #000a}
.g-klok b{display:block;font-weight:600;font-size:calc(9*var(--u));line-height:.95;letter-spacing:-.03em;font-variant-numeric:tabular-nums}.g-klok p{margin:calc(.7*var(--u)) 0 0;font-size:calc(1.9*var(--u));font-weight:500}
.g-wk{position:absolute;z-index:3;left:calc(12.5*var(--u));top:calc(18.5*var(--u));display:flex;flex-wrap:wrap;gap:calc(.8*var(--u))}.g-wk button{display:flex;align-items:center;gap:.5em;height:calc(4.6*var(--u));padding:0 calc(1.4*var(--u));border-radius:9em;background:#ffd873;color:#2b2208;font-weight:600;font-variant-numeric:tabular-nums}.g-wk .af{background:#9df5cd;color:#06291c}
.gls .g-dok{position:absolute;z-index:4;left:calc(2*var(--u));top:50%;transform:translateY(-50%);display:grid;gap:calc(.6*var(--u));padding:calc(.8*var(--u));border-radius:9em}
.g-dok button{padding:0;width:calc(5.6*var(--u));height:calc(5.6*var(--u));border-radius:50%;display:grid;place-items:center}.g-dok [aria-pressed=true]{background:#ffffffe6;color:#1a2230}
svg.gi{width:calc(2.6*var(--u));height:calc(2.6*var(--u));fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round;flex:none}
.gls .g-kant{position:absolute;left:calc(12.5*var(--u));bottom:calc(2*var(--u));display:flex;border-radius:9em;padding:calc(.4*var(--u))}.g-kant button{padding:0 calc(1.5*var(--u));height:calc(4.2*var(--u));border-radius:9em;font-weight:600}.g-kant [aria-pressed=true]{background:#ffffffe6;color:#1a2230;text-shadow:none}
.g-menu,.g-app{display:none}:host([tablet][app]:not([vol])) .g-app{display:block;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:8;padding:18px 28px;border-radius:9em;font-size:20px;font-weight:600;background:#fff;color:#1a2230;text-shadow:none}
.g-pan{position:absolute;right:calc(2*var(--u));top:calc(2*var(--u));bottom:calc(2*var(--u));width:calc(35*var(--u));display:flex;flex-direction:column;gap:calc(1.2*var(--u))}
.g-c{padding:calc(1.4*var(--u)) calc(1.8*var(--u))}.g-vul{flex:1;min-height:0;display:flex;flex-direction:column;justify-content:space-between;gap:calc(1*var(--u))}
.g-pan h2{margin:0;font-size:calc(1.75*var(--u));font-weight:600}.g-pan small{font-size:1em;font-weight:500;color:#fffd}
.g-drie{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:calc(1*var(--u))}.g-drie .gl{padding:calc(1.2*var(--u)) calc(1.3*var(--u));display:grid;gap:calc(.7*var(--u))}.g-drie b{font-size:calc(2.1*var(--u));font-weight:600;display:block;font-variant-numeric:tabular-nums;white-space:nowrap}
.g-kop{display:flex;justify-content:space-between;align-items:baseline;gap:1em}
.g-r{display:flex;align-items:center;gap:calc(1.1*var(--u));min-height:calc(3.6*var(--u));padding:0;width:100%;text-align:left}.g-r>small{margin-left:auto;text-align:right}.g-r h2{white-space:nowrap}
.g-sl{position:relative;height:calc(5.6*var(--u));border-radius:calc(2*var(--u));background:#ffffff2b;overflow:hidden;cursor:pointer;touch-action:none;box-shadow:inset 0 1px 3px #0004}.g-sl i{position:absolute;inset:0 auto 0 0;width:var(--p);background:#fffffff0}
.g-sl svg{position:absolute;left:calc(1.4*var(--u));top:50%;transform:translateY(-50%);color:#8a93a1}
.g-lampen{grid-auto-rows:minmax(0,1fr)}.g-lampen.n7{overflow-y:auto;grid-auto-rows:calc(24*var(--u))}.g-lampen{flex:1;min-height:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:calc(1.2*var(--u))}
.g-lampen.n4{grid-template-columns:repeat(2,minmax(0,1fr))}.g-lp{display:flex;flex-direction:column;align-items:center;gap:calc(1*var(--u));padding:calc(1.4*var(--u)) calc(.8*var(--u));text-align:center}.g-lp h2{font-size:.95em;min-height:2.5em;display:grid;place-items:center}
.g-lp .g-sl{height:auto;flex:1;width:calc(7.2*var(--u));border-radius:calc(2.4*var(--u))}.g-lp .g-sl i{inset:auto 0 0;width:auto;height:var(--p);background:linear-gradient(#fff3cf,#ffd873)}.g-lp .g-sl svg{left:50%;top:auto;bottom:calc(1.4*var(--u));transform:translateX(-50%);color:#8a7640}
.gls .g-kn{min-height:calc(5.2*var(--u));border-radius:9em;font-weight:600;text-align:center;width:100%;flex:none}
.g-groot{margin:0;font-size:calc(5.2*var(--u));font-weight:600;letter-spacing:-.02em;line-height:1;font-variant-numeric:tabular-nums}
.g-st{flex:1;min-height:0;display:flex;align-items:flex-end;gap:calc(.35*var(--u))}.g-st i{flex:1;border-radius:9em;background:#ffd873;min-height:calc(.6*var(--u))}.g-st i.z{background:#ffffff3d}
.g-speel{width:calc(5.4*var(--u));height:calc(5.4*var(--u));padding:0;border-radius:50%;background:#ffffffe6;color:#1a2230;display:grid;place-items:center;flex:none;margin-left:auto}.g-speel svg{fill:currentColor}
.g-nu{display:grid;grid-template-columns:auto minmax(0,1fr);gap:calc(.5*var(--u)) calc(1.6*var(--u));align-items:center;flex:none}.g-hoes{grid-row:1/3;width:calc(9.4*var(--u));height:calc(9.4*var(--u));border-radius:calc(1.6*var(--u));background:#ffffff24;display:grid;place-items:center;overflow:hidden}.g-hoes img{width:100%;height:100%;object-fit:cover}.g-nu h2,.g-nu small,.g-pl span,.g-r h2,.g-r div small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.g-knop{grid-column:2;display:flex;align-items:center;gap:calc(1.4*var(--u))}.g-knop button{width:calc(4.4*var(--u));height:calc(4.4*var(--u));padding:0;border-radius:50%;display:grid;place-items:center;background:#ffffff24}.g-knop .g-speel{width:calc(4.8*var(--u));height:calc(4.8*var(--u));margin:0;background:#ffffffe6}.g-knop svg{fill:currentColor}
.g-uit{display:grid;grid-template-columns:1fr 1fr;gap:calc(.4*var(--u));padding:calc(.4*var(--u))}.gls .g-uit{border-radius:9em;flex:none}.g-uit button{min-height:calc(4.2*var(--u));border-radius:9em;font-weight:600}.g-uit [aria-pressed=true]{background:#ffffffe6;color:#1a2230;text-shadow:none}
.g-pls{overflow-y:auto;overscroll-behavior:contain;min-height:0;flex:1;display:flex;flex-direction:column;gap:calc(.6*var(--u));scrollbar-width:none}.g-pls>small{margin-top:calc(.6*var(--u))}.g-pl{display:flex;align-items:center;gap:calc(1.2*var(--u));padding:0;text-align:left;flex:none;min-height:calc(4.8*var(--u))}.g-pl i{width:calc(4.4*var(--u));height:calc(4.4*var(--u));border-radius:calc(1*var(--u));background:#ffffff24;flex:none;overflow:hidden;display:grid;place-items:center}.g-pl img{width:100%;height:100%;object-fit:cover}
.g-zen{display:grid;flex:none;grid-template-columns:1fr 1fr;gap:calc(1*var(--u))}.g-zen button{min-height:calc(5.4*var(--u));border-radius:calc(2*var(--u));background:#ffffff24;font-weight:600;font-size:calc(1.9*var(--u))}.g-zen [aria-pressed=true]{background:#ffffffe6;color:#1a2230;text-shadow:none}
.gls .punt::after{background:#ffffff40;box-shadow:0 0 6px #0008}.gls .punt[aria-pressed=true]::after{background:#ffd873}.gls .lbl{background:#121824a6}
.gls .vk::before{border-color:#fff}.gls .vk[aria-pressed=true]::before{background:#fff}.gls .rol{flex:1}.gls .dag b{color:#ffd873}
.gls .kaart{flex:1 1 0;min-height:0;border-radius:calc(2.6*var(--u));padding:calc(1*var(--u)) calc(1.8*var(--u))}.gls .kaart h3 svg{display:none}
.g-pr{flex:1;min-height:0;display:grid;grid-template-columns:minmax(0,1fr);grid-template-rows:auto auto minmax(0,1fr) minmax(0,1fr);gap:calc(1*var(--u))}.gls .g-pr .t,.gls .g-pr .g{grid-column:1/-1}.g-pr .t span{display:flex;flex:1;justify-content:space-between;gap:1em}.g-pr .t span,.g-pr .t small{white-space:nowrap}.gls .g-pr .t{font-size:.92em;padding-block:calc(1*var(--u))}.gls .g-pr .st{min-height:0}.gls .g-pr .st i.p{background:#ffffff8c}.gls .g-pr .as{font-size:1em}
.gls.breed .g-pan{left:calc(11*var(--u));width:auto}.gls.breed .g-klok{left:calc(2*var(--u));top:calc(2.4*var(--u));width:calc(7.2*var(--u));text-align:center;z-index:4}.gls.breed .g-klok b{font-size:calc(2.5*var(--u));letter-spacing:0}.gls.breed .g-klok p,.gls.breed .g-kant,.gls.breed #g-pt{display:none}.gls.breed .g-wk{left:auto;right:calc(4*var(--u));top:auto;bottom:calc(3.4*var(--u))}
.g-rec{flex:1;min-height:0;display:grid;grid-template:auto minmax(0,1fr)/minmax(0,1fr);gap:calc(1.2*var(--u));padding:calc(1.6*var(--u)) calc(2*var(--u))}.g-rec .rk small,.g-rec .rs small{color:#fffd}.g-rec .rk h2{font-size:calc(2.5*var(--u))}.g-rec .k{background:#ffffff1f}.g-rec .stp li>b{color:#fff}
@media(max-width:700px){.gls{--u:9.4px;aspect-ratio:auto;min-height:100vh;border-radius:0;font-size:16px;padding:0 14px 110px}
.g-waas{display:block;position:absolute;inset:-6%;width:112%;height:112%;object-fit:cover;filter:blur(28px) brightness(.7);z-index:-2}
.g-foto{position:relative;margin:0 -14px;height:340px;-webkit-mask:linear-gradient(#000 82%,#0000);mask:linear-gradient(#000 82%,#0000)}.g-foto img{object-position:44% 100%}
#g-pt{position:absolute;left:0;top:0;width:100%;height:340px}
.g-klok{left:18px;top:calc(18px + var(--safe-area-inset-top,env(safe-area-inset-top,0px)))}.g-klok b{font-size:60px}.g-klok p{font-size:17px}
.gls .g-menu.aan{display:grid;place-items:center;position:absolute;right:14px;top:calc(18px + var(--safe-area-inset-top,env(safe-area-inset-top,0px)));width:46px;height:46px;border-radius:50%;padding:0}
.gls .g-kant{left:14px;top:278px;bottom:auto}.g-kant button{height:38px;padding:0 14px}.g-wk{left:14px;top:226px}.g-wk button{height:44px}
.g-pan,.gls.breed .g-pan{position:static;width:auto;min-height:440px}.gls.breed .g-foto{height:120px}.gls.breed .g-klok{left:18px;width:auto;top:calc(18px + var(--safe-area-inset-top,env(safe-area-inset-top,0px)))}.gls.breed .g-klok b{font-size:44px}.gls.breed .g-wk{position:fixed;left:14px;right:14px;top:auto;bottom:calc(96px + env(safe-area-inset-bottom))}
.gls .g-dok{position:fixed;left:50%;top:auto;bottom:max(14px,env(safe-area-inset-bottom));transform:translateX(-50%);display:flex;gap:3px;padding:6px;background:linear-gradient(145deg,#ffffff30,#ffffff0d 45%,#ffffff1f),#1218248c}.g-dok button{width:50px;height:50px}
.g-pan h2{font-size:17px}.g-drie b{font-size:19px}.g-r{min-height:44px}.g-lampen{min-height:330px}.gls .g-kn{min-height:50px}.g-st{min-height:110px}.gls .kaart{flex:none;padding:12px 16px}.g-pr{grid-template-rows:none}.g-pr .g{min-height:170px}.g-rec{display:block;padding:16px}.g-zen button{min-height:50px;font-size:17px}.g-hoes{width:100px;height:100px}.g-nu{order:-2}.g-vol{order:-1}.g-knop button{width:50px;height:50px}.g-knop .g-speel{width:56px;height:56px}.g-uit button{min-height:44px}.g-pls{flex:none;overflow:visible}.g-pl{min-height:52px}.g-pl i{width:46px;height:46px}}
@media (prefers-reduced-transparency:reduce){.gls .gl{-webkit-backdrop-filter:none;backdrop-filter:none;background:#2a303bf2}}
:host([vol]){position:fixed;inset:0;z-index:99;overflow:hidden;height:100vh;height:100dvh}
:host([vol]) .maat{width:100%}:host([vol]) .gls,:host([vol]) .sch{aspect-ratio:auto;height:100vh;height:100dvh;border-radius:0;--rb:var(--safe-area-inset-top,env(safe-area-inset-top,0px));--ro:var(--safe-area-inset-bottom,env(safe-area-inset-bottom,0px));--u:min(1cqw,calc(1.7*(1vh - (var(--rb) + var(--ro))/100)))}
@media (min-width:701px){:host([vol]) .g-pan{top:calc(max(2*var(--u),var(--rb) + .6*var(--u)));bottom:calc(max(2*var(--u),var(--ro) + .8*var(--u)))}:host([vol]) .g-klok{margin-top:var(--rb)}:host([vol]) .g-kant{margin-bottom:var(--ro)}}
.g-ls{flex:1;min-height:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(calc(8*var(--u)),1fr));gap:calc(.9*var(--u))}.g-ls button{display:flex;flex-direction:column;justify-content:space-between;align-items:flex-start;text-align:left;min-width:0;padding:calc(.65*var(--u)) calc(.9*var(--u));border-radius:calc(1.8*var(--u));background:#ffffff2b;color:#fff;font-size:calc(1.4*var(--u));font-weight:600;line-height:1.2}.g-ls span{overflow-wrap:anywhere}.g-ls.veel{grid-template-columns:1fr 1fr;gap:calc(.7*var(--u));overflow-y:auto}.g-ls.veel button{flex-direction:row;align-items:center;justify-content:flex-start;gap:calc(.7*var(--u));font-size:calc(1.3*var(--u));min-height:calc(4.4*var(--u));padding:calc(.4*var(--u)) calc(.9*var(--u))}.g-ls.veel .gi{flex:none}.g-ls button[aria-pressed=true]{background:#ffe6a3;color:#3a2c05;text-shadow:none}.g-ls button:disabled{opacity:.45}
#rust{position:fixed;inset:0;z-index:20;background:#0b0d12;overflow:hidden;cursor:pointer}#rust[hidden]{display:none}
#rf{position:absolute;inset:0}
#g-sein{position:absolute;z-index:3;left:calc(12.5*var(--u));top:calc(24.5*var(--u));width:calc(36*var(--u))}.gls.breed #g-sein{display:none}
.sein{display:flex;align-items:flex-start;gap:calc(1.2*var(--u));text-align:left;padding:calc(1.3*var(--u)) calc(1.6*var(--u));border-radius:calc(2*var(--u));background:#ffd873;color:#2b2208;text-shadow:none;font-size:calc(1.6*var(--u));line-height:1.35;font-weight:500;box-shadow:0 6px 24px #0005}.sein b{display:block;font-weight:700;font-size:1.12em}.sein .gi{flex:none;margin-top:.1em}.sein.goedkoop{background:#9df5cd;color:#06291c}.sein.duur{background:#ffb199;color:#3a0f04}
#r-sein{position:absolute;right:4vw;bottom:calc(4vh + var(--safe-area-inset-bottom,env(safe-area-inset-bottom,0px)));width:42vw;display:flex;justify-content:flex-end;--u:1vw}
@media(max-width:700px){#g-sein{display:none}}
.rk1{position:absolute;left:4vw;bottom:calc(4vh + var(--safe-area-inset-bottom,env(safe-area-inset-bottom,0px)));color:#fff;text-shadow:0 2px 14px #000c}.rk1 b{display:block;font-weight:600;font-size:15vh;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}.rk1 p{margin:1vh 0 0;font-size:3.4vh;font-weight:500}
@media (min-width:701px){:host([vol]) .g-dok{gap:calc(.3*var(--u))}}
.g-au{padding:0 .8em;min-height:calc(3.6*var(--u));border-radius:9em;background:#ffffff24;font-weight:600;font-size:.92em;white-space:nowrap;font-variant-numeric:tabular-nums}.g-au[aria-pressed=true]{background:#ffe6a3;color:#3a2c05;text-shadow:none}.g-au:disabled{opacity:.5}
.paars .gl{background:#4A1A28;border-radius:0;box-shadow:none;text-shadow:none;-webkit-backdrop-filter:none;backdrop-filter:none}.paars .g-pan{position:static;width:auto;height:100%;min-height:0}.paars .g-pan small{color:var(--m)}
.paars .g-sl,.paars .g-lp .g-sl,.paars .g-zen button,.paars .g-uit button,.paars .g-au,.paars .g-hoes,.paars .g-pl i,.paars .sein{border-radius:0}.paars .g-sl,.paars .g-zen button,.paars .g-knop button,.paars .g-au,.paars .g-hoes,.paars .g-pl i{background:#5A2433;box-shadow:none}.paars .g-sl i,.paars .g-lp .g-sl i,.paars .g-st i{background:#E8D3B0}.paars .g-st i{border-radius:0}.paars .g-st i.z{background:#E8D3B033}.paars .g-sl svg,.paars .g-lp .g-sl svg{color:#A0766A}
.paars .g-speel,.paars .g-knop .g-speel,.paars .g-zen [aria-pressed=true],.paars .g-uit [aria-pressed=true],.paars .g-au[aria-pressed=true]{background:#E8D3B0;color:#3B1420}
.paars .g-kn{min-height:calc(5.2*var(--u));font-weight:600;width:100%;flex:none;background:#5A2433}.paars .g-uit{flex:none}.paars .kaart{min-height:0;padding:calc(1.4*var(--u)) calc(1.8*var(--u))}.paars .p-pan .rol{flex:1}.paars .p-pan .kaart h3 svg{display:none}
.paars .p-licht .g-lampen{grid-template-columns:repeat(auto-fit,minmax(calc(12*var(--u)),1fr))}.paars .p-licht .g-lampen.n7{grid-auto-rows:minmax(calc(24*var(--u)),1fr)}.paars .p-licht .g-lp .g-sl{width:calc(9*var(--u))}
.paars .pan>.p-pan{grid-row:1/-1}.p-kant{position:absolute;left:50%;bottom:calc(1.6*var(--u));transform:translateX(-50%);display:flex;background:#3B1420d9}.p-kant button{min-height:calc(4.2*var(--u));padding:0 calc(1.6*var(--u));font-weight:600;font-size:calc(1.5*var(--u))}.p-kant [aria-pressed=true]{background:#E8D3B0;color:#3B1420}.boog .sein{position:absolute;left:calc(1.2*var(--u));right:calc(1.2*var(--u));bottom:calc(7*var(--u));font-size:calc(1.4*var(--u))}.paars .g-pr .t,.paars .g-pr .g{grid-column:1/-1}.paars .g-pr .t{display:flex}.paars .g-pr .st{min-height:0}.paars .g-pr .st i.p{background:#E8D3B080}.paars .g-pr .st i.n,.paars .g-pr .st i.b{background:#E8D3B0}.p-dok{display:none}.paars .p-dok{display:grid;position:absolute;z-index:4;left:calc(1.6*var(--u));top:50%;transform:translateY(-50%);gap:calc(.6*var(--u))}.paars .p-dok button{border-radius:0;color:#E8D3B0}.paars .p-dok [aria-pressed=true]{background:#E8D3B0;color:#3B1420}
.p-lamp{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:calc(.8*var(--u))}.p-lamp button{display:flex;align-items:center;gap:calc(.7*var(--u));min-height:calc(5*var(--u));padding:calc(.3*var(--u)) calc(.9*var(--u));text-align:left;background:#5A2433;font-size:calc(1.35*var(--u));font-weight:500;line-height:1.15}.p-lamp button[aria-pressed=true]{background:#E8D3B0;color:#3B1420}.p-lamp button:disabled{opacity:.45}
.p-cijf{display:flex;flex-wrap:wrap;gap:.3em 2em;color:var(--m)}.p-cijf b{color:var(--t);font-weight:600}
@media(min-width:701px){.sch.paars{position:relative;padding-left:calc(9.4*var(--u))}
.paars .p-stroom:not(.p-prijs){display:grid;grid-template:auto minmax(0,1fr) auto/minmax(0,2fr) minmax(0,3fr)}.paars .p-stroom:not(.p-prijs)>:nth-child(2){grid-area:1/2/3/3}.paars .p-stroom:not(.p-prijs)>:nth-child(3){grid-area:2/1/3/2}.paars .p-stroom:not(.p-prijs)>:nth-child(4){grid-area:3/1/4/3}
.paars .p-thuis{display:grid;grid-template:minmax(0,1fr)/repeat(3,minmax(0,1fr))}
.paars .p-muziek{display:grid;grid-template:auto auto auto minmax(0,1fr)/minmax(0,1fr) minmax(0,1fr)}.paars .p-muziek>*{grid-column:1}.paars .p-muziek>.g-vul{grid-area:1/2/5/3}}
@media(max-width:700px){.p-lamp{grid-template-columns:1fr 1fr;margin:14px 0}.p-lamp button{min-height:48px;font-size:14px}.sch.paars{padding-bottom:110px}.paars .g-pan{height:auto}.paars .g-lp .g-sl{min-height:180px}.paars .g-st{flex:none;height:120px}.paars .wk{bottom:calc(92px + env(safe-area-inset-bottom))}.paars .p-dok{position:fixed;left:50%;top:auto;bottom:max(14px,env(safe-area-inset-bottom));transform:translateX(-50%);display:flex;gap:3px;padding:6px;background:#2C0E17}.paars .p-dok button{width:46px;height:46px}.paars .p-stroom,.paars .p-thuis,.paars .p-muziek{gap:12px}}
`;
const G='var(--geel)',M='var(--groen)',GAS='#ff9b5c';
const ic=n=>`<svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="${I[n]||I.huis}"/></svg>`;
const nl=(n,d=0)=>Number(n).toLocaleString('nl-NL',{minimumFractionDigits:d,maximumFractionDigits:d});
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const GI={huis:'M3 11.5 12 4l9 7.5M5.5 10v10h13V10M10 20v-6h4v6',licht:'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.6.5.9 1.2.9 2V16h5.4v-.2c0-.8.3-1.5.9-2A6 6 0 0 0 12 3Z',stroom:'M13 2.500 5 13.500h6l-1 8 8-11h-6l1-8Z',thuis:'M4 6.500l1.500 1.500L8.500 5M4 13.500l1.500 1.500 3-3M12 7h8M12 14h8M12 20h8M5 20h2',muziek:'M9 18V5.500l11-2V16M9 18a2.700 2.700 0 1 1-2.700-2.700A2.700 2.700 0 0 1 9 18ZM20 16a2.700 2.700 0 1 1-2.700-2.700A2.700 2.700 0 0 1 20 16Z',recept:'M4 10h16v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4ZM2.500 10h19M9 6.500V4M12 6.500V3M15 6.500V4',zon:'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8ZM12 2.500v2M12 19.500v2M2.500 12h2M19.500 12h2M5.300 5.300l1.400 1.400M17.300 17.300l1.400 1.400M18.700 5.300l-1.400 1.400M6.700 17.300l-1.400 1.400',buiten:'M10 14V5a2 2 0 1 1 4 0v9a4 4 0 1 1-4 0Z',bak:'M5 7h14M9 7V4.500h6V7M6.500 7l1 13h9l1-13M10 11v5M14 11v5',vaat:'M5 3.500h14v17H5ZM5 8h14M12 11a3 3 0 1 0 0 6 3 3 0 0 0 0-6Z',speel:'M8 5.500v13l10-6.500-10-6.500Z',pauze:'M8 5.500h2.500v13H8zM13.500 5.500H16v13h-2.500z',volg:'M6 6l8 6-8 6ZM17.500 6v12',vorig:'M18 6l-8 6 8 6ZM6.500 6v12',vol:'M4 10v4h3.500L12 18V6L7.500 10H4ZM15.500 9a4 4 0 0 1 0 6M18 6.500a8 8 0 0 1 0 11',wissel:'M4 8h15l-3.500-3.500M20 16H5l3.500 3.500',ha:'M4 5h16v14H4ZM9.5 5v14',menu:'M4 7h16M4 12h16M4 17h16'};
const gic=n=>`<svg class="gi" viewBox="0 0 24 24" aria-hidden="true"><path d="${GI[n]}"/></svg>`;
const SCHERMEN=['glas','paars'];
const ZENDERS=[['Qmusic','https://stream.qmusic.nl/qmusic/mp3'],['Joe','https://stream.joe.nl/joe/mp3']];
const PRIJS='sensor.huize_de_haan_stroomprijs',SEIN='sensor.huize_de_haan_seintje';
const euro=x=>'€\u00a0'+nl(x,2);
const hoofd=s=>s?s[0].toUpperCase()+s.slice(1):s;
const WEER={'clear-night':'Helder',cloudy:'Bewolkt',exceptional:'Extreem weer',fog:'Mist',hail:'Hagel',lightning:'Onweer','lightning-rainy':'Onweer en regen',partlycloudy:'Half bewolkt',pouring:'Zware regen',rainy:'Regen',snowy:'Sneeuw','snowy-rainy':'Natte sneeuw',sunny:'Zonnig',windy:'Veel wind','windy-variant':'Veel wind'};
const VAAT={inactive:'Uit',ready:'Uit',delayedstart:'Start later',run:'Bezig',pause:'Gepauzeerd',actionrequired:'Vraagt aandacht',finished:'Klaar',error:'Storing',aborting:'Stopt'};
const v=(k,x='')=>`<span data-v="${k}" style="font-weight:inherit;color:inherit">${x}</span>`;
const dagnaam=d=>{const n=new Date();n.setHours(0,0,0,0);const t=new Date(d);t.setHours(0,0,0,0);const w=Math.round((t-n)/864e5);return w===0?'Vandaag':w===1?'Morgen':hoofd(d.toLocaleDateString('nl-NL',{weekday:'short',day:'numeric',month:'short'}))};
const uur=d=>d.toLocaleTimeString('nl-NL',{hour:'2-digit',minute:'2-digit'});

class OnsHuisScherm extends HTMLElement{
 constructor(){super();this.attachShadow({mode:'open'});
  let scherm='glas';try{const o=localStorage.getItem('ons-huis-scherm');if(SCHERMEN.includes(o))scherm=o}catch(e){}
  let uit='';try{uit=localStorage.getItem('ons-huis-uit')||''}catch(e){}
  this.S={uit,tab:'huis',kant:'voor',groep:null,rec:null,pers:2,zoek:'',scherm};
  this.rec=null;this.lijst={klusjes:null,boodschappen:null};this.agenda=null;this.stat=null;this.verw=null;
  this.wacht=new Map();this.even={};this.sleep=false;this.cache={};this.klaar=new Set();this.urls=[]}
 setConfig(){} getCardSize(){return 12}
 set panel(p){this._p=p;this._start()} get panel(){return this._p}
 set narrow(n){this._n=n;if(this.op)this._straks()}
 set hass(h){const oud=this._h;this._h=h;if(!this.op){this._start();return}
  if(!oud||oud.entities!==h.entities||(window.haanSpeler?.id&&oud.states[haanSpeler.id]!==h.states[haanSpeler.id])||this.ids.some(i=>oud.states[i]!==h.states[i])||this.nieuweLampen().some(l=>oud.states[l.id]!==h.states[l.id]))this._straks()}
 // Hue-lampen die niet in de instellingen staan komen er vanzelf bij. Groepen en verborgen lampen niet.
 nieuweLampen(){const h=this._h,E=h?.entities,n=E?Object.keys(h.states).length:0;if(!E||!this.C)return[];if(this._nlE===E&&this._nlN===n)return this._nl;this._nlE=E;this._nlN=n;const ken=new Set(this.C.lampen.map(l=>l.id));
  return this._nl=Object.values(E).filter(e=>e.entity_id.startsWith('light.')&&e.platform==='hue'&&!e.hidden&&!ken.has(e.entity_id)&&h.states[e.entity_id]&&!h.states[e.entity_id].attributes.is_hue_group).map(e=>({id:e.entity_id,naam:h.states[e.entity_id].attributes.friendly_name||e.entity_id})).sort((a,b)=>a.naam.localeCompare(b.naam,'nl'))}
 get hier(){return this.hasAttribute('nest')||this.hasAttribute('tablet')}
 get hierN(){return this.hasAttribute('nest')?'Nest':'Tablet'}
 get C(){return this._p?.config?.instellingen}
 connectedCallback(){if(!this.hasAttribute('nest')&&/Android/.test(navigator.userAgent)&&Math.min(screen.width,screen.height)>=600){this.setAttribute('tablet','');this.setAttribute('vol','');this._rustL??=e=>this._wakker(e);window.addEventListener('pointerdown',this._rustL,true);this.laatst=Date.now();clearInterval(this.t3);this.t3=setInterval(()=>this._rustKijk(),10000)}this._start()}
 // Start Home Assistant opnieuw, dan verdwijnt het dashboard even. Een tablet waar niemand aan zit gaat vanzelf terug.
 _terug(){if(!this.hasAttribute('tablet')||Date.now()-(this.laatst||0)<3000)return;clearInterval(window.haanTerug);const stop=()=>{clearInterval(window.haanTerug);window.removeEventListener('pointerdown',stop,true)};window.addEventListener('pointerdown',stop,true);
  window.haanTerug=setInterval(()=>{if(location.pathname.startsWith('/ons-huis')){if(this.isConnected)stop();return}if(document.querySelector('home-assistant')?.hass?.panels?.['ons-huis']){stop();history.replaceState(null,'','/ons-huis');window.dispatchEvent(new CustomEvent('location-changed',{detail:{replace:true}}))}},3000)}
 disconnectedCallback(){this._terug();clearInterval(this.t3);this.fo?.stop();if(this._rustL)window.removeEventListener('pointerdown',this._rustL,true);this.rustAan=false;if(this.S.radio!=null)this.radioDoe('stop');clearInterval(this.t1);clearInterval(this.t2);clearTimeout(this.tk);this.uit?.forEach(u=>Promise.resolve(u).then(f=>f&&f()).catch(()=>{}));this.uit=[];
  for(const [k,w] of this.wacht){clearTimeout(w.t);w.doe()}this.wacht.clear();this.urls.forEach(u=>URL.revokeObjectURL(u));this.urls=[];this.op=false;this.cache={}}
 $(i){return this.shadowRoot.getElementById(i)}
 st(id){const s=id&&this._h.states[id];return !s||s.state==='unavailable'||s.state==='unknown'?null:s}
 num(id){const s=this.st(id),n=s?parseFloat(s.state):NaN;return Number.isFinite(n)?n:null}

 _start(){if(this.op||!this._h||!this._p||!this.isConnected)return;this.op=true;this.uit=[];const C=this.C;
  if(!document.getElementById('ons-huis-letters')){const l=document.createElement('link');l.id='ons-huis-letters';l.rel='stylesheet';l.href='https://fonts.googleapis.com/css2?family=Figtree:wght@400;500;600&family=Bodoni+Moda:ital,opsz,wght@0,6..96,500..700;1,6..96,500&family=Jost:wght@400;500;600&display=swap';document.head.append(l)}
  if(!C){this.ids=[];this.shadowRoot.innerHTML=`<style>${CSS}</style><main><div class="maat"><div class="sch"><button class="menu" data-a="menu" aria-label="Menu">${ic('menu')}</button><p class="melding">Bijna klaar. Ga naar Instellingen, Apparaten en diensten, Huize de Haan, klik op het tandwiel en voeg het zipbestand toe.</p></div></div></main>`;this._luister();return}
  this.ids=['sun.sun',C.weer,...Object.values(C.zon),...Object.values(C.net),C.gas,...Object.values(C.vaatwasser),C.afval.eerst,...Object.values(C.afval.soorten),...C.lampen.map(l=>l.id),C.klusjes,C.wekkers,PRIJS,SEIN,C.muziek?.speler].filter(Boolean);
  this.shadowRoot.innerHTML=`<style>${CSS}</style><main><div class="maat"><div class="sch" id="sch"><div class="top"><div class="tl"><button class="menu" id="menu" data-a="menu" aria-label="Menu">${ic('menu')}</button><b id="klok"></b><div class="wk" id="wk" role="status"></div></div></div><div class="g-dok p-dok" id="p-dok" role="navigation" aria-label="Schermen"></div>
<div class="links"><div class="beeld" id="beeld">${['voor','achter'].map(k=>`<img id="i-${k}-dag" data-src="${k}-dag.jpg" alt="${hoofd(k)}kant van ons huis"><img id="i-${k}-avond" data-src="${k}-schemer.jpg" alt="">`).join('')}${C.lampen.map((l,i)=>`<img class="l" id="l-${i}" data-src="${esc(l.laag)}" alt="">`).join('')}
<div class="chip" id="c-zon">Zon <em>${v('zon')}</em></div><div class="chip" id="c-huis">Huis <em>${v('huis')}</em></div><div class="chip" id="c-net">${v('netN')} <em>${v('netW')}</em></div><div id="punten"></div>
<div class="kant" id="kant"><button data-k="voor">Voor</button><button data-k="achter">Achter</button></div></div><div class="k lijst" id="lijst"></div></div><div class="pan" id="pan"></div></div>
<div class="gls${this.hier?' nep':''}" id="gls" hidden><img class="g-waas" id="g-waas" alt=""><div class="g-foto" id="g-foto"><img id="g-avond" alt="Ons huis"><img id="g-dag" alt="">${C.lampen.map((l,i)=>`<img class="l" id="g-l${i}" alt="">`).join('')}</div><div id="g-pt"></div>
<div class="g-klok"><b>${v('klok')}</b><p>${v('dag')}, buiten ${v('buiten')}</p></div><div class="g-wk" id="g-wk" role="status"></div><div id="g-sein" role="status"></div><button class="gl g-menu" id="g-menu" data-a="menu" aria-label="Menu">${gic('menu')}</button><button class="gl g-app" data-a="app">Scherm aan houden</button>
<div class="gl g-kant" id="g-kant"><button data-k="voor">Voor</button><button data-k="achter">Achter</button></div><div class="gl g-dok" id="g-dok" role="navigation" aria-label="Schermen"></div><div class="g-pan" id="g-pan"></div></div></div></main><div id="rust" hidden><div id="rf"></div><div id="r-sein"></div><div class="rk1"><b>${v('klok')}</b><p>${v('dag')}, buiten ${v('buiten')}</p></div></div>`;
  this._luister();this._beelden();this._haal('recepten.json').then(r=>r.json()).then(j=>{this.rec=j}).catch(()=>{this.rec=[]}).finally(()=>this._straks());
  const c=this._h.connection;
  for(const k of ['klusjes','boodschappen'])if(C[k])this.uit.push(c.subscribeMessage(m=>{this.lijst[k]=m.items||[];this._straks()},{type:'todo/item/subscribe',entity_id:C[k]}).catch(()=>{}));
  if(C.weer)this.uit.push(c.subscribeMessage(m=>{this.verw=m.forecast;this._straks()},{type:'weather/subscribe_forecast',entity_id:C.weer,forecast_type:'daily'}).catch(()=>{}));
  this._traag();this.t2=setInterval(()=>this._traag(),3e5);this.t1=setInterval(()=>this._tik(),500);this._teken()}
 _haal(n){const u=`/api/huize_de_haan/bestand/${n}?s=${this._p.config.stempel}`;return this._h.fetchWithAuth(u).then(r=>{if(!r.ok)throw Error(r.status);return r})}
 async _beelden(){const per={};for(const e of this.shadowRoot.querySelectorAll('img[data-src]')){const n=e.dataset.src;try{per[n]??=this._haal(n).then(r=>r.blob()).then(b=>{const u=URL.createObjectURL(b);this.urls.push(u);return u});e.src=await per[n]}catch(x){e.remove()}}this.gelijk={};this._straks()}
 async _traag(){const C=this.C,a=new Date();a.setHours(0,0,0,0);const S=[C.zon.totaal,C.net.afname,C.net.terug,C.gas].filter(Boolean);
  try{const r=await this._h.callWS({type:'recorder/statistics_during_period',start_time:a.toISOString(),period:'5minute',statistic_ids:S,types:['change']});const u=Array(24).fill(0),som={};
   for(const i of S){som[i]=r[i]?.length?0:null;for(const x of r[i]||[]){const d=Math.max(0,x.change||0);som[i]+=d;if(i===C.zon.totaal)u[new Date(x.start).getHours()]+=d}}this.stat={u,som}}catch(e){}
  try{const b=new Date(a);b.setDate(b.getDate()+14);const nu=Date.now(),l=(await Promise.all(C.agendas.map(i=>this._h.callApi('GET',`calendars/${i}?start=${encodeURIComponent(a.toISOString())}&end=${encodeURIComponent(b.toISOString())}`)))).flat();
   this.agenda=l.map(e=>{const heel=!!e.start.date;const p=x=>heel?new Date(x.date+'T00:00'):new Date(x.dateTime);return{t:e.summary,heel,b:p(e.start),e:p(e.end)}}).filter(e=>e.e>nu).sort((x,y)=>x.b-y.b)}catch(e){this.agenda??=Object.assign([],{fout:true})}
  this._straks()}
 _straks(){if(this.tk)return;this.tk=setTimeout(()=>{this.tk=0;if(!this.op||!this.C)return;if(this.sleep){this._straks();return}this._teken()},120)}

 // ---- gegevens ----
 get avond(){return this._h.states['sun.sun']?.state==='below_horizon'}
 // De laatste helderheid per lamp, zodat hij na uit en aan hetzelfde brandt.
 get helder(){if(!this._helder){try{this._helder=JSON.parse(localStorage.getItem('ons-huis-helder'))||{}}catch(e){this._helder={}}}return this._helder}
 bewaar(id,b){if(!b||this.helder[id]===b)return;this.helder[id]=b;try{localStorage.setItem('ons-huis-helder',JSON.stringify(this.helder))}catch(e){}}
 lampKlik(l){if(!l?.er)return;if(l.on)this.bewaar(l.id,l.b);this.lampZet(l,l.on?0:this.helder[l.id]||100);this.cache['g-pan']=this.cache.pan=null;this._straks()}
 lampen(){return[...this.C.lampen,...this.nieuweLampen()].map((l,i)=>{const s=this.st(l.id),e=this.even[l.id];let on=s?.state==='on',b=on?Math.max(1,Math.round((s.attributes.brightness??255)/2.55)):0;if(e&&e.tot>Date.now()){on=e.b>0;b=e.b}if(on&&!(e&&e.tot>Date.now()))this.bewaar(l.id,b);return{...l,i,er:!!s&&s.state!=='unavailable',on,b}})}
 cijfers(){const C=this.C,z=this.num(C.zon.vermogen),n=this.num(C.net.vermogen);return{zon:z,net:n,huis:n==null||(z==null&&(n<0||!this.avond))?null:Math.max(0,n+(z||0))}}
 waarden(){const C=this.C,d=this.cijfers(),w=x=>x==null?'–':nl(Math.round(x))+'\u00a0W',k=(x,u,p=1)=>x==null?'–':nl(x,p)+'\u00a0'+u,s=this.stat?.som||{},we=this.st(C.weer),va=this.vaat();
  return{zon:w(d.zon),huis:w(d.huis),netN:d.net!=null&&d.net<0?'Terug naar net':'Van het net',netW:w(d.net==null?null:Math.abs(d.net)),buiten:k(we?.attributes.temperature,'°C'),buitenW:WEER[we?.state]||'',zonD:k(this.num(C.zon.vandaag)??s[C.zon.totaal],'kWh'),af:k(s[C.net.afname],'kWh'),te:k(s[C.net.terug],'kWh'),gas:k(s[C.gas],'m³',2),vaat:va.t}}
 vaat(){const V=this.C.vaatwasser,s=this.st(V.status);if(!s)return{t:'Niet bereikbaar',ok:0};const e=this.st(V.einde),p=this.num(V.voortgang);let t=VAAT[s.state]||s.state;
  if(s.state==='run'){const m=e?Math.round((new Date(e.state)-Date.now())/6e4):NaN;t=m>0?`Nog ${m>=60?Math.floor(m/60)+' uur '+String(m%60).padStart(2,'0'):m+' min'}`:p!=null?`Bezig, ${nl(p)}%`:'Bezig'}
  return{t,ok:s.state==='finished'}}
 datum(x){const m=/(\d{2})-(\d{2})-(\d{4})/.exec(x||'');return m?new Date(+m[3],m[2]-1,+m[1]):null}
 afval(){const s=this.st(this.C.afval.eerst);if(!s)return null;const i=s.state.indexOf(':'),d=this.datum(s.state);return d&&i>0?{d,w:s.state.slice(i+1).trim()}:null}
 afvalT(){const a=this.afval();return a?`${esc(a.w)}, ${dagnaam(a.d).toLowerCase()}`:'Geen gegevens'}
 morgen(){const n=new Date();n.setDate(n.getDate()+1);const f=(this.verw||[]).find(x=>new Date(x.datetime).toDateString()===n.toDateString());return f?`${WEER[f.condition]||''}, ${nl(Math.round(f.temperature))} °C`:'–'}
 // Bericht over stroom. Aantikken haalt het weg tot er iets nieuws is.
 sein(){const s=this._h?.states[SEIN],a=s?.attributes;if(!a?.soort||!this.hier)return '';const id=s.state+a.tekst;if(this.seinWeg===id)return '';return `<button class="sein ${esc(a.soort)}" data-sein="${esc(id)}" aria-label="${esc(s.state)}. ${esc(a.tekst)} Tik om te verbergen">${gic(a.soort==='zon'?'zon':'stroom')}<span><b>${esc(s.state)}</b>${esc(a.tekst)}</span></button>`}
 wekkers(){return this.st(this.C.wekkers)?.attributes.wekkers||[]}

 // ---- schermen ----
 t(i,n,x,k='',c=''){return `<div class="k t ${k}"${c?` style="--c:${c}"`:''}>${ic(i)}<span>${n}<small>${x}</small></span></div>`}
 lichtT(){const a=this.lampen().filter(l=>l.on);return a.length?`${a.length} aan · ${Math.round(a.reduce((s,l)=>s+l.b,0)/a.length)}%`:'Alles uit'}
 klusRij(n=99){const L=this.lijst.klusjes;if(!L)return '<p class="leeg">Laden…</p>';if(!L.length)return '<p class="leeg">Alles is gedaan 🐓</p>';const o=this._h.states[this.C.klusjes]?.attributes.opgepakt_door||{};
  return L.slice(0,n).map(k=>`<button class="vk" data-vk="${esc(k.uid)}" aria-pressed="${this.wacht.has('klusjes'+k.uid)}"><span>${esc(k.summary)}</span>${o[k.uid]?`<small>${esc(o[k.uid])} pakt dit</small>`:''}</button>`).join('')}
 boodRij(){const L=this.lijst.boodschappen;if(!L)return '<p class="leeg">Laden…</p>';return L.length?L.map(k=>`<button class="vk" data-vb="${esc(k.uid)}" aria-pressed="${this.wacht.has('boodschappen'+k.uid)}"><span>${esc(k.summary)}</span></button>`).join(''):'<p class="leeg">Niets op de lijst</p>'}
 dagen(n){const A=this.agenda;if(!A)return '<p class="leeg">Laden…</p>';return A.length?A.slice(0,n).map(e=>{const d=e.b<new Date().setHours(0,0,0,0)?new Date():e.b;return `<p class="dag"><b>${dagnaam(d)}</b><span>${e.heel?'':uur(e.b)+' '}${esc(e.t)}</span></p>`}).join(''):`<p class="leeg">${A.fout?'Agenda is niet bereikbaar':'Geen afspraken de komende twee weken'}</p>`}
 uren(){return (this.st(PRIJS)?.attributes.uren||[]).map(([s,p])=>({s:new Date(s),p}))}
 blok(U,n){let b=null;for(let i=0;i+n<=U.length;i++){const w=U.slice(i,i+n);if(w[n-1].s-w[0].s!==(n-1)*36e5)continue;const g=w.reduce((a,u)=>a+u.p,0)/n;if(!b||g<b.g-1e-9)b={g,v:w[0].s,t:new Date(+w[n-1].s+36e5)}}return b}
 prijzen(){const U=this.uren(),nu=Math.floor(Date.now()/36e5)*36e5;if(!U.length)return `<div class="k g" style="grid-row:span 3"><header><span>Stroomprijzen</span></header><p class="leeg">Nog geen prijzen. Voeg in Home Assistant de integratie EnergyZero toe.</p><div></div></div>`;
  const R=U.filter(u=>+u.s>=nu),b=this.blok(R,Math.min(3,R.length)),d=R.reduce((a,u)=>u.p>a.p?u:a),n=R[0],mx=Math.max(...U.map(u=>u.p),.05),w=u=>`${dagnaam(u).toLowerCase()} ${uur(u)}`;
  const dag=t=>{const u=U.filter(x=>dagnaam(x.s)===t);return u.length?`<div class="k g"><header><span>${t}</span><small>${t==='Vandaag'&&+n?.s===nu?`<b style="font-size:inherit;color:${G}">nu ${euro(n.p)}</b> · `:''}gemiddeld ${euro(u.reduce((a,x)=>a+x.p,0)/u.length)}</small></header><div class="st">${u.map(x=>`<i class="${x.s>=b.v&&x.s<b.t?'b':+x.s===nu?'n':+x.s<nu?'z':'p'}" style="height:${Math.max(3,x.p/mx*100)}%" title="${uur(x.s)} · ${euro(x.p)}"></i>`).join('')}</div><div class="as"><span>00:00</span><span>06:00</span><span>12:00</span><span>18:00</span><span>24:00</span></div></div>`:`<div class="k g"><header><span>${t}</span></header><p class="leeg">De prijzen van morgen komen rond 15:00 uur.</p><div></div></div>`};
  return this.t('blad',`Goedkoopst ${euro(b.g)}`,`${w(b.v)}–${uur(b.t)}`,'h',M)+this.t('net',`Duurst ${euro(d.p)}`,w(d.s),'h',GAS)+dag('Vandaag')+dag('Morgen')}
 kaart(i,n,x,sub='',c='',k=''){return `<div class="k kaart ${k}"${c?` style="--c:${c}"`:''}><h3>${ic(i)}${n}${sub?`<small>${sub}</small>`:''}</h3>${x}</div>`}
 recept(){const S=this.S,R=this.rec;if(!R)return '<p class="leeg">Recepten laden…</p>';const r=R.find(x=>x.id===S.rec),tb=`<button data-a="terug">${ic('terug')}Terug</button>`;
  if(r)return `<div class="rk">${tb}<h2>${esc(r.name)}</h2><small>${esc(r.time)}</small></div><div class="kook"><section class="k ing"><div class="pm"><button data-a="pmin" aria-label="Minder">−</button>${S.pers} ${esc(eenheid(r,S.pers))}<button data-a="pplus" aria-label="Meer">+</button></div><dl>${r.ing.map(i=>`<dt>${i[0]==null?'':esc(hv(i[0]*S.pers/r.base)+(i[1]?' '+i[1]:''))}</dt><dd>${esc(i[2])}</dd>`).join('')}</dl></section><section class="stp"><ol>${r.steps.map((s,i)=>`<li><b>${i+1}</b><span>${esc(s[0])}</span>${s[1]>0?`<button data-kw="${i}" aria-label="Kookwekker ${+s[1]} minuten">${ic('wekker')}${+s[1]} min</button>`:''}</li>`).join('')}</ol></section></div>`;
  if(S.groep)return `<div class="rk">${tb}<h2>${esc(S.groep)}</h2></div><div class="rs twee">${kaartjes(R.filter(x=>x.groep===S.groep))}</div>`;
  return `<div class="rk"><h2>Wat eten we?</h2><label class="zoek">${ic('zoek')}<input id="zoek" type="search" placeholder="Zoek gerecht of ingrediënt" value="" aria-label="Zoek gerecht of ingrediënt"></label></div><div class="rs" id="rs"></div>`}
 vulZoek(){const e=this.$('rs');if(!e)return;const q=this.S.zoek.toLowerCase().trim();e.className='rs'+(q?' twee':'');
  if(q){e.innerHTML=kaartjes(this.rec.filter(r=>(r.name+' '+r.ing.map(i=>i[2]).join(' ')).toLowerCase().includes(q)));return}
  const m=new Map();for(const r of this.rec)m.set(r.groep,(m.get(r.groep)||0)+1);e.innerHTML=[...m].map(([g,n])=>`<button class="k" data-rg="${esc(g)}"><b>${esc(g)}</b><small>${n} ${n===1?'recept':'recepten'}</small></button>`).join('')||'<p>Geen recepten gevonden.</p>'}
 keuken(){const d=this.cijfers(),a=this.afval(),B=this.lijst.boodschappen,snel=a&&['Vandaag','Morgen'].includes(dagnaam(a.d));
  return `<div class="par"><div class="kl"><div><time>${v('klok')}</time><p>${v('dag')} · ${v('buiten')}</p></div><div class="mk" id="mk">${d.zon>400?`<span>${ic('zonnig')}Veel zon</span>`:''}${snel?`<span>${ic('bak')}${this.afvalT()}</span>`:''}</div></div>
<div class="twee-k"><div><h3>Agenda</h3>${this.dagen(4)}</div><div><h3>Klusjes</h3><div class="rol">${this.klusRij()}</div></div></div>
<div><h3>Boodschappen</h3>${B?.length?B.map(b=>esc(b.summary)).join(' · '):'Niets op de lijst'}</div>
<div class="p-lamp">${this.lampen().slice(0,8).map(l=>`<button data-l="${l.i}" aria-pressed="${l.on}"${l.er?'':' disabled'}>${gic('licht')}<span>${esc(l.naam)}</span></button>`).join('')}</div><div class="p-cijf"><span>Zon <b>${v('zon')}</b></span><span>Huis <b>${v('huis')}</b></span><span>Vaatwasser <b>${v('vaat')}</b></span></div><button class="naarrec" data-t="recept">Recepten${ic('terug')}</button></div>
<figure class="boog"><img id="boog" alt="Ons huis"><div class="p-kant">${['voor','achter'].map(k=>`<button data-k="${k}" aria-pressed="${this.S.kant===k}">${hoofd(k)}</button>`).join('')}</div>${this.sein()}</figure>`}
 wissel(k=''){return `<button class="ws" data-a="wissel" aria-label="Naar het huisscherm">${ic('wissel')}${k}</button>`}

 zet(id,h){if(this.cache[id]===h)return false;const e=this.$(id);if(!e)return false;e.innerHTML=h;this.cache[id]=h;return true}
 _teken(){const S=this.S,pa=S.scherm==='paars',st=pa&&S.tab==='huis',R=this.shadowRoot,cl=this.$('sch').classList;this.toggleAttribute('paars',pa);const gl=S.scherm==='glas';this.toggleAttribute('glas',gl);this.$('gls').hidden=!gl;this.$('sch').style.display=gl?'none':'';
  if(gl){const w=this.$('wk')||this.wkEl;if(w)R.querySelector('.tl').append(w);this.zet('pan','');this.zet('p-dok','');this._glas();return}this.zet('g-pan','');this.zet('p-dok',this.dok(this._muz(),'Naar het huisscherm'));
  for(const [c,x] of [['vol',pa||S.tab==='recept'],['paars',pa],['start',st]])cl.toggle(c,x);this.$('pan').classList.toggle('thuisp',!pa&&S.tab==='thuis');
  this.$('menu').style.display=this._n||this._h.dockedSidebar==='always_hidden'?'':'none';
  const va=this.vaat(),a=this.afval(),K=this.lijst.klusjes;
  this.zet('lijst',[['vaat','Vaatwasser',v('vaat'),va.ok],['bak','Container',this.afvalT(),a&&dagnaam(a.d)==='Vandaag'],['klus','Klusjes',K?K.length?K.length+' open':'Alles gedaan':'…',K&&!K.length]].map(([i,n,x,o])=>`<div class="rij${o?' ok':''}">${ic(i)}<span>${n}</span><span>${x}</span></div>`).join(''));
  const f=R.activeElement?.id,inv=this.$('nieuw')?.value,rol=[...R.querySelectorAll('.rol,.stp,.ing,.g-pls,.g-lampen')].map(e=>e.scrollTop),wk=this.$('wk');
  const h=st?this.keuken():S.tab==='recept'?this.recept():`<div class="g-pan p-pan p-${S.tab}${S.prijs?' p-prijs':''}">${this.gpan()}</div>`;
  if(this.cache.pan!==h){wk?.remove();this.wkEl=wk||this.wkEl;this.zet('pan',h);
   const z=this.$('zoek');if(z){z.value=S.zoek;this.vulZoek()}if(inv&&this.$('nieuw'))this.$('nieuw').value=inv;if(['zoek','nieuw'].includes(f))this.$(f)?.focus();
   if(this.houd===S.tab+S.rec)[...R.querySelectorAll('.rol,.stp,.ing,.g-pls,.g-lampen')].forEach((e,i)=>e.scrollTop=rol[i]||0);this.houd=S.tab+S.rec}
  const plek=st?this.$('mk'):R.querySelector('.tl');if(this.wkEl||wk){const w=this.wkEl||wk;if(w.parentElement!==plek)plek.append(w)}
  for(const b of this.$('kant').children)b.setAttribute('aria-pressed',b.dataset.k===S.kant);
  const av=this.avond;for(const k of['voor','achter'])for(const p of['dag','avond']){const e=this.$(`i-${k}-${p}`);if(e)e.style.opacity=+(S.kant===k&&(av?'avond':'dag')===p)}
  const bo=this.$('boog');if(bo){const u=this.$(`i-${S.kant}-${av?'avond':'dag'}`)?.src;if(u&&bo.src!==u)bo.src=u}
  const L=this.lampen();for(const l of L){const e=this.$('l-'+l.i);if(e)e.style.opacity=S.kant===l.kant&&l.on?(l.b/100)**.6*(av?1:.45):0}
  this.zet('punten',L.filter(l=>l.kant===S.kant&&l.er).map(l=>`<button class="punt" data-l="${l.i}" style="left:${l.x}%;top:${l.y}%" aria-pressed="${l.on}" aria-label="${esc(l.naam)}">${l.label?`<span class="lbl">${esc(l.label)}</span>`:''}</button>`).join(''));
  const pl=(i,x,y)=>{const e=this.$(i);e.style.left=x+'%';e.style.top=y+'%'};S.kant==='voor'?(pl('c-zon',78,17),pl('c-huis',50,56)):(pl('c-zon',49,37),pl('c-huis',80,63));pl('c-net',2.5,3.5);
  this._tik();this._vul()}
 _vul(){const n=new Date(),w={...this.waarden(),klok:uur(n),dag:hoofd(n.toLocaleDateString('nl-NL',{weekday:'long',day:'numeric',month:'long'}))};for(const e of this.shadowRoot.querySelectorAll('[data-v]')){const x=w[e.dataset.v]??'';if(e.textContent!==x)e.textContent=x}}
 _tik(){if(!this.C)return;const n=uur(new Date());if(this.$('klok')&&this.$('klok').textContent!==n){this.$('klok').textContent=n;this._vul()}
  const W=this.wekkers(),nu=Date.now(),e=this.$('wk');for(const w of W)if(!w.klaar&&new Date(w.eind)-nu>1500)this.klaar.add(w.id);else if(new Date(w.eind)<=nu&&this.klaar.delete(w.id))bel();
  const h=this.radioRij()+W.map(w=>{const r=Math.max(0,Math.ceil((new Date(w.eind)-nu)/1000)),k=w.klaar||!r;return `<button class="${k?'af':''}" data-ks="${esc(w.id)}" aria-label="${esc(w.naam)}: wekker weghalen">${ic('wekker')}${esc(w.naam)} ${k?'klaar':Math.floor(r/60)+':'+String(r%60).padStart(2,'0')}</button>`}).join('');
  if(e&&this.cache.wk!==h){e.innerHTML=h;this.cache.wk=h}if(this.S.scherm==='glas')this.zet('g-wk',h.slice(this.radioRij().length))}

 // ---- glas ----
 gsl(k,x,n,i,o=''){return `<div class="g-sl" role="slider" tabindex="0" data-s="${k}"${o?' data-o="1" aria-orientation="vertical"':''} aria-label="${esc(n)}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${x}" style="--p:${x}%"><i></i>${gic(i)}</div>`}
 get bar(){const M=this.C.muziek;return M?this.st(M.speler):null}
 get kies(){const nest=this.hier,M=this.C.muziek;return !M?'nest':!nest?'bar':this.S.uit||'nest'}
 // De tablet zelf als speler van Music Assistant. window.haanSpeler blijft bestaan als het dashboard opnieuw wordt opgebouwd.
 get tab(){const T=window.haanSpeler;return this.hasAttribute('tablet')&&T?.id?this.st(T.id):null}
 get opTab(){return this.kies==='nest'&&this.hasAttribute('tablet')&&!!this.C.muziek}
 async tabKoppel(){const T=window.haanSpeler??={};
  if(!window.HuizeSpeler){if(!T.laad)T.laad=new Promise(k=>{const s=document.createElement('script');s.src='/huize_de_haan_static/speler.js?v='+(this._p?.config?.versie||'');s.onload=s.onerror=()=>{T.laad=null;k()};document.head.append(s)});await T.laad;if(!window.HuizeSpeler)throw Error('De speler laadt niet')}
  if(!T.p){const p=T.p=new HuizeSpeler({url:`ws://${location.hostname}:8927/sendspin`,clientName:'Tablet',productName:'Ons huis',manufacturer:'Huize de Haan',softwareVersion:this._p?.config?.versie||'1',correctionMode:'quality-local',unpairedAccess:true});p.setVolume(this.S.vol??100)}
  const u=T.p.unlock();u?.catch?.(()=>{});if(T.id&&T.p.isConnected&&this.tab&&this.tab.state!=='unavailable')return T.id;
  return T.bezig??=(async()=>{try{await Promise.race([u,new Promise(k=>setTimeout(k,1500))]);if(!T.p.isConnected){try{await Promise.race([T.p.connect(),new Promise((_,f)=>setTimeout(()=>f(Error()),8000))])}catch(e){const p=T.p;T.p=null;try{p.disconnect()}catch(x){}throw Error('De tablet bereikt Music Assistant niet')}}
   const a=(await this._h.callWS({type:'call_service',domain:'huize_de_haan',service:'tablet_speler',service_data:{client_id:HuizeSpelerId()},return_response:true})).response;if(!a?.speler)throw Error({niet_goedgekeurd:'Keur de speler Tablet eerst goed in Music Assistant',niet_in_home_assistant:'Music Assistant geeft de speler Tablet niet door',geen_music_assistant:'Music Assistant is niet gestart'}[a?.reden]||'De tablet is nog geen speler');
   return T.id=a.speler}finally{T.bezig=null}})()}
 // Tikken op de andere speler neemt de muziek mee.
 kiesUit(u){const S=this.S,van=this.kies,M=this.C.muziek;S.uit=u;try{localStorage.setItem('ons-huis-uit',u)}catch(e){}if(van===u||!this.hasAttribute('tablet'))return;const speelt=e=>['playing','buffering'].includes(e?.state);
  if(u==='nest'){if(!speelt(this.bar))return;if(S.barz!=null){this.zender(S.barz);return}this.neemMee(M.speler,()=>this.tabKoppel())}
  else if(S.radio!=null)this.zender(S.radio);else if(speelt(this.tab))this.neemMee(haanSpeler.id,async()=>M.speler)}
 neemMee(van,naar){const S=this.S,n=this.st(van)?.attributes.media_title||'Muziek';this.bezig(n,async()=>{const e=await naar();await this._h.callService('music_assistant','transfer_queue',{source_player:van,auto_play:true},{entity_id:e})},()=>'Overzetten lukte niet')}
 bezig(naam,doe,fout){const S=this.S;S.mfout='';S.mbezig=naam;clearTimeout(this.mt);const klaar=f=>{if(S.mbezig!==naam)return;S.mbezig='';S.mfout=f||'';clearTimeout(this.mt);if(f)this.mt=setTimeout(()=>{S.mfout='';this._rt()},9000);this._rt()};this.mt=setTimeout(()=>klaar(),25000);doe().then(()=>setTimeout(()=>klaar(),4000),e=>klaar(e instanceof Error&&e.message||fout()));this._rt()}
 // Wat er nu speelt: de radio op de tablet zelf, of Music Assistant op de tablet of de soundbar.
 mu(){const S=this.S,M=this.C.muziek;if(S.radio!=null)return{waar:'nest',aan:true,naam:ZENDERS[S.radio][0],sub:S.radioFout?'Verbinden…':'Speelt op de '+this.hierN};
  const tb=this.opTab,w=tb?'tab':'bar',b=tb?this.tab:this.bar,a=b?.attributes||{},spl=['playing','buffering'].includes(b?.state),ps=b?.state==='paused';
  if(S.mfout)return{waar:w,aan:spl,naam:'Dat lukte niet',sub:S.mfout,rust:!spl};
  if(S.mbezig&&!spl)return{waar:w,aan:false,naam:S.mbezig,sub:'Wordt gestart…',rust:true};
  if(b&&(spl||ps)&&(a.media_title||a.media_artist))return{waar:w,aan:spl,naam:a.media_title||a.media_artist,sub:[a.media_title?a.media_artist||a.media_album_name:'',spl?'':'Gepauzeerd'].filter(Boolean).join(' · ')||(tb?'Tablet':M.naam),beeld:a.entity_picture,lijst:true};
  if(this.kies==='bar')return{waar:'bar',aan:spl,naam:M.naam,sub:b?spl?'Speelt':'Staat uit':'Niet bereikbaar',rust:true};
  return{waar:'nest',aan:false,naam:ZENDERS[S.zender||0][0],sub:'Radio staat uit',rust:true}}
 get doel(){return this.opTab?window.haanSpeler?.id:this.C.muziek.speler}
 speelKnop(p){const S=this.S;return `<button class="g-speel" ${p.waar==='nest'||p.waar==='tab'&&!p.lijst&&!p.aan?`data-ra="${p.aan?'stop':S.zender||0}"`:p.lijst||p.aan?`data-mu="${p.aan?'media_pause':'media_play'}"`:`data-mz="${S.zender||0}"`} aria-label="${p.aan?'Pauze':'Afspelen'}">${gic(p.aan?'pauze':'speel')}</button>`}
 speler(){const p=this.mu();return `<div class="g-r"><div><h2>${esc(p.naam)}</h2><small>${esc(p.sub)}</small></div>${this.speelKnop(p)}</div>`}
 muziekP(){const S=this.S,nest=this.hier,M=this.C.muziek,p=this.mu(),u=this.kies,B=S.bieb,bar=this.bar,vol=u==='bar'?Math.round((bar?.attributes.volume_level??0)*100):window.haanSpeler?.p?.volume??S.vol??100;
  const rij=(t,i)=>`<button class="g-pl" data-mp="${i}" data-ms="${t}"><i>${B[t][i].beeld?`<img src="${esc(B[t][i].beeld)}" alt="" loading="lazy">`:gic('muziek')}</i><span>${esc(B[t][i].naam)}${B[t][i].wie?`<small> · ${esc(B[t][i].wie)}</small>`:''}</span></button>`;
  const lijst=!M?'':!B?'<small>Afspeellijsten laden…</small>':(B.playlist.length||B.album.length)?(B.playlist.length?'<small>Afspeellijsten</small>'+B.playlist.map((_,i)=>rij('playlist',i)).join(''):'')+(B.album.length?'<small>Albums</small>'+B.album.map((_,i)=>rij('album',i)).join(''):''):'<small>Nog geen afspeellijsten. Geef ze in Spotify of Music Assistant een hartje.</small>';
  return `<div class="gl g-c g-nu"><div class="g-hoes">${p.beeld?`<img src="${esc(p.beeld)}" alt="">`:gic('muziek')}</div><div><h2>${esc(p.naam)}</h2><small>${esc(p.sub)}</small></div><div class="g-knop">${p.lijst?`<button data-mu="media_previous_track" aria-label="Vorige">${gic('vorig')}</button>`:''}${this.speelKnop(p)}${p.lijst?`<button data-mu="media_next_track" aria-label="Volgende">${gic('volg')}</button>`:''}</div></div>
${nest&&M?`<div class="gl g-uit"><button data-uit="nest" aria-pressed="${u==='nest'}">${this.hierN}</button><button data-uit="bar" aria-pressed="${u==='bar'}">${esc(M.naam)}</button></div>`:''}<div class="gl g-c g-vul" style="justify-content:start"><div class="g-zen">${ZENDERS.map((z,i)=>`<button data-mz="${i}" aria-pressed="${p.aan&&(p.waar==='nest'?S.radio===i:S.barz===i)}">${z[0]}</button>`).join('')}</div>${M?`<div class="g-pls">${lijst}</div>`:''}</div>
<div class="gl g-vol" style="flex:none;padding:calc(.9*var(--u)) calc(1.8*var(--u))">${this.gsl('vol',vol,'Volume','vol')}</div>`}
 async haalMuziek(){const S=this.S;if(!this.C.muziek||S.biebT>Date.now()-6e5)return;S.biebT=Date.now();try{const r=await this._h.callWS({type:'call_service',domain:'huize_de_haan',service:'muziek',service_data:{},return_response:true});S.bieb=r.response}catch(e){S.biebT=0;S.bieb??={playlist:[],album:[],radio:[]}}this._straks()}
 speelBar(naam,uri,soort,z=null){const S=this.S,tb=this.opTab&&z==null;if(S.radio!=null)this.radioDoe('stop');S.barz=tb?null:z;
  this.bezig(naam,async()=>{const e=tb?await this.tabKoppel():this.C.muziek.speler;await this._h.callService('music_assistant','play_media',{media_id:uri,media_type:soort,enqueue:'replace'},{entity_id:e})},()=>{S.barz=null;return soort==='radio'?'Zender is niet bereikbaar':'Spotify gaf dit niet door'})}
 zender(i){const S=this.S;if(this.kies==='nest'){if(['playing','buffering'].includes(this.bar?.state)&&S.barz!=null)this.doe('media_player','media_stop',{},this.C.muziek.speler);S.barz=null;S.mfout='';this.radioDoe(String(i));return}
  S.zender=i;const n=ZENDERS[i][0],f=S.bieb?.radio?.find(r=>r.naam.toLowerCase().replace(/[^a-z]/g,'')===n.toLowerCase());this.speelBar(n,f?.uri||ZENDERS[i][1],'radio',i)}
 gpan(){const S=this.S,L=this.lampen(),aan=L.filter(l=>l.on),gem=aan.length?Math.round(aan.reduce((a,l)=>a+l.b,0)/aan.length):0,K=this.lijst.klusjes,B=this.lijst.boodschappen,nest=this.hier,rij=(i,n,x)=>`<div class="g-r">${gic(i)}${n}<small>${x}</small></div>`;
  if(S.tab==='licht')return `<div class="g-lampen n${L.length>6?7:L.length}">${L.map(l=>`<div class="gl g-lp${l.er?'':' weg'}"><h2>${esc(l.naam)}</h2>${this.gsl(l.i,l.b,l.naam,'licht','v')}<button class="g-au" data-l="${l.i}" aria-pressed="${l.on}"${l.er?'':' disabled'} id="gt-${l.i}">${l.er?l.on?'Aan · '+l.b+'%':'Uit':'Weg'}</button></div>`).join('')}</div><button class="gl g-kn" data-a="uit">Alles uit</button>`;
  if(S.tab==='stroom'&&S.prijs)return `<div class="g-pr">${this.prijzen().replace(/class="k /g,'class="gl k ')}</div><button class="gl g-kn" data-a="prijs">Verberg prijzen</button>`;
  if(S.tab==='stroom'){const u=this.stat?.u||[],mx=Math.max(.3,...u),nu=new Date().getHours();return `<div class="gl g-c"><small>${v('netN')}</small><p class="g-groot">${v('netW')}</p></div><div class="gl g-c g-vul"><div class="g-kop"><h2>Zon vandaag</h2><small>${v('zonD')}</small></div><div class="g-st">${Array.from({length:15},(_,i)=>i+7).map(h=>`<i class="${h>nu||!u[h]?'z':''}" style="height:${Math.max(4,(u[h]||0)/mx*100)}%"></i>`).join('')}</div><div class="g-kop"><small>07:00</small><small>14:00</small><small>21:00</small></div></div>
<div class="gl g-c">${rij('stroom','Afgenomen',v('af'))}${rij('zon','Teruggeleverd',v('te'))}${rij('buiten','Gas',v('gas'))}</div><button class="gl g-kn" data-a="prijs">Wanneer is stroom goedkoop?</button>`}
  if(S.tab==='thuis')return this.kaart('klus','Klusjes',`<div class="rol">${this.klusRij()}</div>`,K?.length?K.length+' open':'','','gl')+this.kaart('kar','Boodschappen',`<div class="rol">${this.boodRij()}</div><form class="erbij" id="erbij"><input id="nieuw" placeholder="Melk, eieren…" aria-label="Boodschap toevoegen" autocomplete="off" enterkeyhint="done"><button aria-label="Toevoegen">+</button></form>`,B?.length?String(B.length):'','','gl')+this.kaart('klok','Agenda',`<div class="rol">${this.dagen(8)}</div>`,'','','gl');
  if(S.tab==='muziek')return this.muziekP();
  if(S.tab==='recept')return `<div class="gl g-rec">${this.recept()}</div>`;
  return `<div class="g-drie"><div class="gl">${gic('zon')}<span>Zon<b>${v('zon')}</b></span></div><div class="gl">${gic('stroom')}<span>Huis<b>${v('huis')}</b></span></div><div class="gl">${gic('buiten')}<span>Buiten<b>${v('buiten')}</b></span></div></div>
<div class="gl g-c g-vul"><div class="g-kop"><h2>Licht</h2><small id="glt">${this.lichtT()}</small></div>${this.hasAttribute('tablet')?`<div class="g-ls${L.length>3?' veel':''}">${L.map(l=>`<button data-l="${l.i}" aria-pressed="${l.on}"${l.er?'':' disabled'}>${gic('licht')}<span>${esc(l.naam)}</span></button>`).join('')}</div>`:''}${aan.length||!this.hasAttribute('tablet')?this.gsl('alle',gem,'Helderheid van de lampen die aan zijn','licht'):''}</div>${nest||this.C.muziek?`<div class="gl g-c">${this.speler()}</div>`:''}
<div class="gl g-c">${rij('bak','Container',this.afvalT())}${rij('vaat','Vaatwasser',v('vaat'))}<button class="g-r" data-t="thuis">${gic('thuis')}Klusjes<small>${K?K.length?K.length+' open':'Alles gedaan':'…'}</small></button></div>`}
 _muz(){const S=this.S,mus=this.hier||!!this.C.muziek,bs=this.bar?.state==='playing';if(bs&&!this.barS&&S.radio==null&&!S.mbezig&&!['playing','buffering'].includes(this.tab?.state))S.uit='bar';this.barS=bs;if(S.tab==='muziek'){if(!mus)S.tab='huis';else this.haalMuziek()}return mus}
 dok(mus,wissel){return [['huis','Overzicht'],['licht','Lampen'],['stroom','Energie'],['thuis','Huishouden'],['recept','Recepten'],...(mus?[['muziek','Muziek']]:[])].map(([k,n])=>`<button data-t="${k}" aria-label="${n}" aria-pressed="${this.S.tab===k}">${gic(k)}</button>`).join('')+`<button data-a="wissel" aria-label="${wissel}">${gic('wissel')}</button>`+(this.hasAttribute('tablet')?`<button data-a="ha" aria-label="Menu van Home Assistant">${gic('ha')}</button>`:'')}
 _glas(){const S=this.S,R=this.shadowRoot,nest=this.hier,g=this.$('gls'),av=this.avond,L=this.lampen();const mus=this._muz();g.classList.toggle('breed',S.tab==='recept');this.$('g-menu').classList.toggle('aan',!!this._n&&!this.hasAttribute('tablet'));this.toggleAttribute('app',!!this._h?.auth?.external?.config?.hasSettingsScreen);
  this.zet('g-dok',this.dok(mus,'Naar het keukenscherm'));
  const f=R.activeElement?.id,inv=this.$('nieuw')?.value,q='.rol,.stp,.ing,.rs,.g-pls',rol=[...g.querySelectorAll(q)].map(e=>e.scrollTop);
  if(this.zet('g-pan',this.gpan())){const z=this.$('zoek');if(z){z.value=S.zoek;this.vulZoek()}if(inv&&this.$('nieuw'))this.$('nieuw').value=inv;if(['zoek','nieuw'].includes(f))this.$(f)?.focus();const h=S.tab+S.rec+S.groep;if(this.ghoud===h)[...g.querySelectorAll(q)].forEach((e,i)=>e.scrollTop=rol[i]||0);this.ghoud=h}
  for(const b of this.$('g-kant').children)b.setAttribute('aria-pressed',b.dataset.k===S.kant);
  const bron=(e,id)=>{const u=this.$(id)?.src;if(u&&e.src!==u)e.src=u};bron(this.$('g-dag'),`i-${S.kant}-dag`);bron(this.$('g-avond'),`i-${S.kant}-avond`);bron(this.$('g-waas'),`i-${S.kant}-${av?'avond':'dag'}`);this.$('g-avond').style.opacity=1;this.$('g-dag').style.opacity=av?0:1;
  for(const l of L){const e=this.$('g-l'+l.i);if(!e)continue;bron(e,'l-'+l.i);e.style.opacity=S.kant===l.kant&&l.on?(l.b/100)**.6*(av?1:.45):0}
  const se=this.sein();this.zet('g-sein',se);this.zet('r-sein',se);this._gplek();this._tik();this._vul()}
 _gplek(){const S=this.S,fo=this.$('g-foto'),w=fo.clientWidth,h=fo.clientHeight,m=innerWidth<=700,g=this.$('gls');if(!w)return;const z=Math.max(w/1120,h/700),dx=(w-1120*z)*(m?.44:.5),dy=h-700*z;
  this.zet('g-pt',this.lampen().filter(l=>l.kant===S.kant&&l.er).map(l=>{const x=dx+l.x*11.2*z,y=dy+l.y*7*z;return x<16||x>w-16?'':`<button class="punt" data-l="${l.i}" style="left:${x}px;top:${y}px" aria-pressed="${l.on}" aria-label="${esc(l.naam)}">${l.label?`<span class="lbl">${esc(l.label)}</span>`:''}</button>`}).join(''));
  if(!g.classList.contains('nep'))return;
  // Echt matglas is zwaar voor een Nest Hub. Daarom één keer een klein wazig plaatje, dat elk paneel op zijn plek toont.
  const av=this.avond,imgs=[[this.$(av?'g-avond':'g-dag'),1],...this.lampen().filter(l=>l.kant===S.kant&&l.on).map(l=>[this.$('g-l'+l.i),(l.b/100)**.6*(av?1:.45)])],k=JSON.stringify([w,imgs.map(([e,o])=>[e.src,e.complete&&e.naturalWidth,o.toFixed(2)])]);
  if(k!==this.gk){if(imgs.some(([e])=>!e.src||!e.complete||!e.naturalWidth)){clearTimeout(this.gt);this.gt=setTimeout(()=>this._straks(),300)}
   else{this.gk=k;const c=document.createElement('canvas'),W=c.width=192,H=c.height=Math.round(192*h/w),x=c.getContext('2d'),s=W/w;x.filter='blur(1.4px) saturate(1.6)';for(const [e,o] of imgs){x.globalAlpha=o;x.globalCompositeOperation=o===1&&e===imgs[0][0]?'source-over':'screen';x.drawImage(e,dx*s,dy*s,1120*z*s,700*z*s)}
    g.style.setProperty('--waas',`url(${c.toDataURL('image/jpeg',.9)})`);g.style.setProperty('--W',w+'px');g.style.setProperty('--H',h+'px')}}
  const r=g.getBoundingClientRect();for(const e of g.querySelectorAll('.gl')){const q=e.getBoundingClientRect();e.style.setProperty('--x',r.left-q.left+'px');e.style.setProperty('--y',r.top-q.top+'px')}}
 gzet(e,x,vast){x=Math.max(0,Math.min(100,Math.round(x)));const k=e.dataset.s;e.style.setProperty('--p',x+'%');e.setAttribute('aria-valuenow',x);if(k==='vol'){if(this.kies==='bar'){if(vast)this.doe('media_player','volume_set',{volume_level:x/100},this.C.muziek.speler);return}this.S.vol=x;if(this.ra)this.ra.volume=x/100;window.haanSpeler?.p?.setVolume(x);return}
  const t=this.$('gt-'+k);if(t)t.textContent=x?'Aan · '+x+'%':'Uit';if(!vast)return;const L=this.lampen();if(k==='alle'){const a=L.filter(l=>l.on);for(const l of a.length?a:L.slice(0,1))this.lampZet(l,x)}else this.lampZet(L[+k],x);this.cache['g-pan']=this.cache.pan=null;this._straks()}
 _gluister(){const R=this.shadowRoot;let s=null,x=0,b0=null;const plek=e=>{const r=s.getBoundingClientRect();x=s.dataset.o?(r.bottom-e.clientY)/r.height*100:(e.clientX-r.left)/r.width*100;this.gzet(s,x)};
  R.addEventListener('pointerdown',e=>{s=e.target.closest('.g-sl');if(!s)return;this.sleep=true;try{s.setPointerCapture(e.pointerId)}catch(err){}
   // Een lamp: tikken zet hem aan of uit, pas bij slepen verandert de helderheid.
   b0=s.dataset.o?{x:e.clientX,y:e.clientY}:null;if(!b0)plek(e)});R.addEventListener('pointermove',e=>{if(!s)return;if(b0){if(Math.hypot(e.clientX-b0.x,e.clientY-b0.y)<10)return;b0=null}plek(e)});
  R.addEventListener('pointerup',()=>{if(s){if(b0)this.lampKlik(this.lampen()[+s.dataset.s]);else this.gzet(s,x,true)}s=b0=null});R.addEventListener('pointercancel',()=>{if(s&&!b0)this.gzet(s,x,true);s=b0=null});
  R.addEventListener('keydown',e=>{const b=e.target.closest?.('.g-sl'),d={ArrowUp:5,ArrowRight:5,ArrowDown:-5,ArrowLeft:-5}[e.key];if(b?.dataset.o&&[' ','Enter'].includes(e.key)){e.preventDefault();this.lampKlik(this.lampen()[+b.dataset.s]);return}if(b&&d){e.preventDefault();this.gzet(b,+b.getAttribute('aria-valuenow')+d,true)}});
  new ResizeObserver(()=>{if(this.S.scherm==='glas'&&this.op&&this.C)this._straks()}).observe(this)}

 // ---- rust: familiefoto's op de keukentablet ----
 _wakker(e){this.laatst=Date.now();if(!this.rustAan)return;e.preventDefault();e.stopPropagation();const stil=x=>{x.preventDefault();x.stopPropagation()};window.addEventListener('click',stil,{capture:true,once:true});setTimeout(()=>window.removeEventListener('click',stil,true),600);
  this.rustAan=false;this.fo?.stop();const r=this.$('rust');if(r)r.hidden=true}
 _rustKijk(){const S=this.S,min=this.C?.rust??5;if(!this.op||!this.C||!min||this.rustAan)return;if(this.wekkers().length||(S.tab==='recept'&&S.rec))this.laatst=Date.now()-Math.max(0,min-2)*6e4;if(Date.now()-this.laatst>=min*6e4)this._rust()}
 async _rust(){this.rustAan=true;this.setAttribute('vol','');const S=this.S,r=this.$('rust');S.tab='huis';S.rec=S.groep=null;S.prijs=false;r.hidden=false;this._teken();
  if(!window.HuizeFotos)await new Promise(k=>{const s=document.createElement('script');s.src='/huize_de_haan_static/fotos.js?v='+(this._p?.config?.versie||'');s.onload=s.onerror=k;document.head.append(s)});if(!this.rustAan||!window.HuizeFotos)return;
  this.fo??=new window.HuizeFotos(this.$('rf'),{lijst:()=>this._fotos().catch(()=>[]),haal:async u=>{const r=await this._h.fetchWithAuth(u);if(!r.ok)throw Error(r.status);return r.blob()},leeg:()=>this.$(`i-${this.S.kant}-${this.avond?'avond':'dag'}`)?.src});this.fo.start()}
 // Het Immich-album met 'keuken' in de naam, en anders de favorieten.
 async _fotos(){const b=i=>this._h.callWS({type:'media_source/browse_media',media_content_id:'media-source://immich'+(i?'/'+i:'')}),id=c=>c.media_content_id.replace('media-source://immich/',''),uit=[];
  for(const e of (await b('')).children||[]){const u=id(e);let L=[];try{const al=((await b(u+'|albums')).children||[]).filter(a=>/keuken/i.test(a.title));for(const a of al)L.push(...((await b(id(a))).children||[]))}catch(x){}
   if(!L.length)try{L=(await b(u+'|favorites|favorites')).children||[]}catch(x){}
   for(const c of L){const d=id(c).split('|');if((d[5]||'').startsWith('image/'))uit.push(`/immich/${u}/${d[3]}/preview/image/jpeg`)}}
  for(let i=uit.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[uit[i],uit[j]]=[uit[j],uit[i]]}return uit}

 // ---- radio, op de Nest of tablet zelf ----
 radioRij(){if(!this.hier)return '';const S=this.S;const p=this.mu();if(p.waar!=='nest'&&p.aan)return `<button class="ra speelt" data-mu="media_pause" aria-label="Pauze">${ic('radio')}${esc(p.naam.length>18?p.naam.slice(0,17)+'…':p.naam)}${ic('stop')}</button>`;if(S.radio!=null)return `<button class="ra speelt" data-ra="stop" aria-label="${ZENDERS[S.radio][0]} stoppen">${ic('radio')}${S.radioFout?'Verbinden…':ZENDERS[S.radio][0]}${ic('stop')}</button>`;
  return S.radioKies?ZENDERS.map((z,i)=>`<button class="ra" data-mz="${i}">${z[0]}</button>`).join('')+`<button class="ra" data-ra="dicht" aria-label="Sluiten">×</button>`:`<button class="ra" data-ra="kies">${ic('radio')}Radio</button>`}
 _rt(){this._tik();this._straks()}
 radioDoe(x){const S=this.S;clearTimeout(this.rk);S.radioKies=x==='kies';if(S.radioKies){this.rk=setTimeout(()=>{S.radioKies=false;this._rt()},15000);return}if(x==='dicht')return;
  this.ra?.pause();this.ra?.removeAttribute('src');this.ra=null;clearTimeout(this.rt);S.radioFout=false;S.radio=x==='stop'?null:+x;if(S.radio!=null){S.zender=S.radio;S.mbezig='';S.mfout='';if(['playing','buffering'].includes(this.tab?.state))this.doe('media_player','media_stop',{},haanSpeler.id)?.catch?.(()=>{});this.radioStart()}}
 radioStart(){const S=this.S,a=new Audio();a.volume=(S.vol??100)/100;this.ra=a;S.radioFout=true;const weer=()=>{if(this.ra!==a)return;this.ra=null;a.removeAttribute('src');S.radioFout=true;this.rt=setTimeout(()=>{if(S.radio!=null)this.radioStart()},5000);this._rt()};
  a.onplaying=()=>{if(this.ra===a){S.radioFout=false;this._rt()}};a.onerror=weer;a.onended=weer;let t=-1;const kijk=setInterval(()=>{if(this.ra!==a){clearInterval(kijk);return}if(a.currentTime===t){clearInterval(kijk);weer()}t=a.currentTime},20000);
  a.src=ZENDERS[S.radio][1]+'?t='+Date.now();a.play().catch(()=>{})}

 // ---- bedienen ----
 doe(d,s,data,e){return this._h.callService(d,s,data,e?{entity_id:e}:undefined)}
 lampZet(l,b){this.bewaar(l.id,b);this.even[l.id]={b,tot:Date.now()+2500};setTimeout(()=>this._straks(),2600);(b?this.doe('light','turn_on',{brightness_pct:b},l.id):this.doe('light','turn_off',{},l.id))?.catch?.(()=>{delete this.even[l.id];this._straks()})}
 vink(k,uid){const s=k+uid,w=this.wacht.get(s);if(w){clearTimeout(w.t);this.wacht.delete(s);return}
  const doe=()=>this.doe('todo','update_item',{item:uid,status:'completed'},this.C[k]);this.wacht.set(s,{doe,t:setTimeout(async()=>{try{await doe()}catch(e){}this.wacht.delete(s);this._straks()},4000)})}
 _luister(){if(this.geluisterd)return;this.geluisterd=true;this._gluister();const R=this.shadowRoot,S=this.S;
  R.addEventListener('pointerdown',e=>{if(e.target.closest('button,input[type=range]'))this.sleep=true});for(const n of['pointerup','pointercancel'])window.addEventListener(n,()=>setTimeout(()=>{this.sleep=false},0));
  R.addEventListener('submit',e=>{e.preventDefault();const i=this.$('nieuw'),d=i.value.split(',').map(x=>x.trim()).filter(Boolean);if(!d.length)return;i.value='';(async()=>{for(const x of d)await this.doe('todo','add_item',{item:x},this.C.boodschappen)})().catch(()=>{if(!i.value)i.value=d.join(', ')})});
  R.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const x=b.dataset;
   if(x.mu){this.S.mfout='';this.S.mbezig='';this.doe('media_player',x.mu,{},this.doel)?.catch?.(()=>{});return}
   if(x.mz){S.radioKies=false;this.zender(+x.mz);this._rt();return}
   if(x.uit){this.kiesUit(x.uit);this._rt();return}
   if(x.mp){const i=S.bieb[x.ms][+x.mp];if(!this.hasAttribute('tablet'))S.uit='bar';this.speelBar(i.naam,i.uri,x.ms);return}
   if(x.ra){this.radioDoe(x.ra);this._rt();return}
   if(x.a==='ha'){const uit=this.hasAttribute('vol');this.toggleAttribute('vol');this._straks();
    if(uit&&(this._n||this._h?.dockedSidebar==='always_hidden'))setTimeout(()=>this.dispatchEvent(new CustomEvent('hass-toggle-menu',{bubbles:true,composed:true,detail:{open:true}})),60);return}
   if(x.a==='app'){this.setAttribute('vol','');this._straks();this._h?.auth?.external?.fireMessage({type:'config_screen/show'});return}
   if(x.sein){this.seinWeg=x.sein;this._straks();return}
   if(x.a==='menu'){this.dispatchEvent(new Event('hass-toggle-menu',{bubbles:true,composed:true}));return}
   if(x.t){if(x.t==='recept'&&S.tab==='recept'){S.rec=S.groep=null;S.zoek=''}S.tab=x.t;if(x.t==='muziek'&&this.hasAttribute('tablet')&&this.C.muziek)this.tabKoppel().then(()=>this._rt(),()=>{})}
   else if(x.a==='wissel'){S.scherm=SCHERMEN[(SCHERMEN.indexOf(S.scherm)+1)%2];try{localStorage.setItem('ons-huis-scherm',S.scherm)}catch(err){}}
   else if(x.a==='prijs')S.prijs=!S.prijs;
   else if(x.a==='energie'){history.pushState(null,'','/energy');window.dispatchEvent(new CustomEvent('location-changed',{detail:{replace:false}}));return}
   else if(x.vk)this.vink('klusjes',x.vk);else if(x.vb)this.vink('boodschappen',x.vb);
   else if(x.rg)S.groep=x.rg;else if(x.rr){S.rec=x.rr;S.pers=this.rec.find(r=>r.id===x.rr).base}
   else if(x.a==='terug'){if(S.rec)S.rec=null;else S.groep=null}
   else if(x.a==='pmin')S.pers=Math.max(1,S.pers-1);else if(x.a==='pplus')S.pers=Math.min(20,S.pers+1);
   else if(x.kw){geluid();const s=this.rec.find(r=>r.id===S.rec).steps[+x.kw];this.doe('huize_de_haan','kookwekker_starten',{naam:s[2]||'Wekker',minuten:+s[1]});return}
   else if(x.ks){this.doe('huize_de_haan','kookwekker_stoppen',{id:x.ks});return}
   else if(x.k)S.kant=x.k;
   else if(x.l)this.lampKlik(this.lampen()[+x.l]);
   else if(x.a==='uit'){for(const l of this.lampen())if(l.on)this.lampZet(l,0)}else return;
   this._teken();if((x.rr||x.rg||x.a==='terug'||x.t)&&innerWidth<=700)this.scrollTo(0,0)});
  R.addEventListener('input',e=>{const r=e.target;if(r.id==='zoek'){S.zoek=r.value;this.vulZoek();return}if(r.type!=='range')return;r.style.setProperty('--p',r.value+'%');const t=r.id==='s-alle'?null:this.$('t-'+r.id.slice(2));if(t)t.textContent=+r.value?r.value+'%':'Uit'});
  R.addEventListener('change',e=>{const r=e.target;if(r.type!=='range')return;const b=+r.value,k=r.id.slice(2),L=this.lampen();if(k==='alle'){const a=L.filter(l=>l.on);for(const l of a.length?a:L.slice(0,1))this.lampZet(l,b)}else this.lampZet(L[+k],b);this.cache.pan=null;this._straks()})}
}
const eenheid=(r,n)=>r.unit==='personen'?(n===1?'persoon':'personen'):n===1&&r.unitOne?r.unitOne:r.unit;
const kaartjes=a=>a.length?a.map(r=>`<button class="k" data-rr="${esc(r.id)}"><b>${esc(r.name)}</b><small>${esc(r.time)}</small></button>`).join(''):'<p>Geen recept gevonden.</p>';
const hv=n=>{if(n==null)return '';if(n>=10)return nl(n>=100?Math.round(n/10)*10:Math.round(n));const h=Math.floor(n+.04),f=n-h;const b=[[.125,'⅛'],[.25,'¼'],[1/3,'⅓'],[.5,'½'],[2/3,'⅔'],[.75,'¾']].reduce((a,c)=>Math.abs(c[0]-f)<Math.abs(a[0]-f)?c:a,[f<.06?f:9,'']);return f<.06?String(h):f>.9?String(h+1):(h||'')+b[1]};
let ac=null;const geluid=()=>{try{ac=ac||new AudioContext();ac.resume()}catch(e){}};
const bel=()=>{if(!ac)return;try{for(const [i,f] of [[0,880],[.22,1175]]){const o=ac.createOscillator(),g=ac.createGain(),t0=ac.currentTime+i;o.frequency.value=f;g.gain.setValueAtTime(.25,t0);g.gain.exponentialRampToValueAtTime(.001,t0+.9);o.connect(g).connect(ac.destination);o.start(t0);o.stop(t0+1)}}catch(e){}};
if(!customElements.get('ons-huis-scherm'))customElements.define('ons-huis-scherm',OnsHuisScherm);
