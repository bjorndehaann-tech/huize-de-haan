// Familiefoto's op het hele scherm. Altijd de hele foto, staande foto's per twee
// en een wazige rand in plaats van zwart. Voor de tv en voor de tablet in rust.
(()=>{
const STIJL=`.hf-s{position:absolute;inset:0;overflow:hidden;opacity:0;transition:opacity 1.6s;display:flex;align-items:center;justify-content:center;gap:1.2vh;background:#0b0d12}
.hf-s.aan{opacity:1}.hf-s canvas{position:absolute;inset:0;width:100%;height:100%}
.hf-s img{position:relative;display:block;height:100%;width:auto;max-width:100%;object-fit:contain}.hf-s.twee img{max-width:calc(50% - .6vh)}
.hf-s.vol img{width:100%;object-fit:cover}`;
const schud=a=>{for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a};
window.HuizeFotos=class{
  // lijst(): alle foto's, haal(foto): blob, leeg(): adres van een plaatje als er geen foto's zijn
  constructor(el,{lijst,haal,leeg,tijd=20}){Object.assign(this,{el,lijst,haal,leeg,tijd});this.rij=[];this.wacht=null;
    if(!el.querySelector('style')){const s=document.createElement('style');s.textContent=STIJL;el.append(s)}}
  async start(){this.aan=true;this.nr=(this.nr||0)+1;await this._toon(this.nr)}
  stop(){this.aan=false;clearTimeout(this.t);this.klaar=null;for(const s of [...this.el.querySelectorAll('.hf-s')])this._weg(s)}
  volgende(){if(!this.aan||this.bezig)return;clearTimeout(this.t);this._toon(this.nr)}
  _weg(s){for(const i of s.querySelectorAll('img'))if(i.src.startsWith('blob:')&&i!==this.wacht?.img)URL.revokeObjectURL(i.src);s.remove()}
  async _laad(id){const u=URL.createObjectURL(await this.haal(id));const img=new Image();img.alt='';img.src=u;try{await img.decode()}catch(e){URL.revokeObjectURL(u);throw e}return{id,img,staand:img.naturalHeight>img.naturalWidth*1.05}}
  async _pak(){if(!this.rij.length){this.rij=schud([...(await this.lijst())]);this.aantal=this.rij.length;const n=this.aantal-1;if(n>0&&this.rij[n]===this.vorig)[this.rij[0],this.rij[n]]=[this.rij[n],this.rij[0]]}return this.vorig=this.rij.pop()}
  // De volgende dia. Een staande foto wacht op een tweede, desnoods uit de volgende ronde.
  async _maak(){let mis=0;for(let n=0;n<=(this.aantal||1)*2+2&&mis<4;n++){let id;try{id=await this._pak()}catch(e){break}if(id==null)break;
      if(this.wacht?.id===id){if(this.aantal>1&&n<=this.aantal)continue;const w=this.wacht;this.wacht=null;return this._dia([w.img])}
      let f;try{f=await this._laad(id)}catch(e){mis++;continue}
      if(!f.staand)return this._dia([f.img]);
      if(this.wacht){const w=this.wacht;this.wacht=null;return this._dia([w.img,f.img])}
      this.wacht=f}
    if(this.wacht){const w=this.wacht;this.wacht=null;return this._dia([w.img])}
    const u=this.leeg?.();if(!u)return null;const img=new Image();img.alt='';img.src=u;try{await img.decode()}catch(e){return null}return this._dia([img])}
  _dia(imgs){const s=document.createElement('div'),c=document.createElement('canvas'),W=c.width=96,H=c.height=54,x=c.getContext('2d'),b=W/imgs.length;s.className='hf-s'+(imgs.length>1?' twee':'');
    x.filter='blur(3px) brightness(.5) saturate(1.2)';
    imgs.forEach((i,n)=>{const w=i.naturalWidth,h=i.naturalHeight,z=Math.max((b+12)/w,(H+12)/h);x.save();x.beginPath();x.rect(n*b,0,b,H);x.clip();x.drawImage(i,n*b+(b-w*z)/2,(H-h*z)/2,w*z,h*z);x.restore()});
    // Alleen vullend als er bijna niets afvalt.
    if(imgs.length===1){const v=(imgs[0].naturalWidth/imgs[0].naturalHeight)/((this.el.clientWidth||16)/(this.el.clientHeight||9));if(v>.95&&v<1.05)s.classList.add('vol')}
    s.append(c,...imgs);return s}
  async _toon(nr){this.bezig=true;let s=null;try{s=await(this.klaar||this._maak())}catch(e){}this.klaar=null;this.bezig=false;if(!this.aan||nr!==this.nr){if(s)this._weg(s);return}
    if(s){const oud=[...this.el.querySelectorAll('.hf-s')];this.el.append(s);s.offsetWidth;s.classList.add('aan');setTimeout(()=>oud.forEach(o=>this._weg(o)),1900);this.klaar=this._maak();this.klaar.catch(()=>{})}
    this.t=setTimeout(()=>this._toon(nr),(s?this.tijd:15)*1000)}
};
if(!window.FOTOS)return;
// ---- de pagina op de tv ----
const B=window.FOTOS,d=document;
d.body.innerHTML=`<style>html,body{margin:0;height:100%;background:#0b0d12;overflow:hidden;color:#fff;font-family:Figtree,Roboto,"Segoe UI",sans-serif}#f{position:fixed;inset:0}
#k{position:fixed;left:4vw;bottom:5vh;text-shadow:0 .2vh 1.6vh #000c,0 0 .5vh #0008}#k b{display:block;font-weight:600;font-size:13vh;line-height:1;letter-spacing:-.03em;font-variant-numeric:tabular-nums}#k p{margin:1vh 0 0;font-size:3.2vh;font-weight:500}
#m{position:fixed;inset:0;display:grid;place-items:center;text-align:center;font-size:4vh;line-height:1.5;padding:0 12vw}#m[hidden]{display:none}</style><div id="f"></div><div id="m" hidden></div><div id="k"><b></b><p></p></div>`;
const $=q=>d.querySelector(q);let buiten=null;
const klok=()=>{const n=new Date();$('#k b').textContent=n.toLocaleTimeString('nl-NL',{hour:'2-digit',minute:'2-digit'});const t=n.toLocaleDateString('nl-NL',{weekday:'long',day:'numeric',month:'long'});$('#k p').textContent=t[0].toUpperCase()+t.slice(1)+(buiten==null?'':`, buiten ${Number(buiten).toLocaleString('nl-NL',{maximumFractionDigits:1})}\u00a0°C`)};
const haal=async p=>{const r=await fetch(B+p,{cache:p==='/lijst'?'no-store':'default'});if(!r.ok)throw Error(r.status);return r};
const meld=t=>{$('#m').hidden=!t;$('#m').textContent=t};
const lijst=async()=>{let j;try{j=await(await haal('/lijst')).json()}catch(e){if(!d.querySelector('.hf-s'))meld('Home Assistant is even niet bereikbaar.');throw e}
  buiten=j.buiten;klok();meld(j.fotos.length?'':j.immich?'Er staan nog geen foto’s in het album Keuken.':'Koppel eerst Immich in Home Assistant.');return j.fotos};
klok();setInterval(klok,5000);setInterval(()=>haal('/lijst').then(r=>r.json()).then(j=>{buiten=j.buiten}).catch(()=>{}),6e5);
const F=new window.HuizeFotos($('#f'),{lijst,haal:async i=>(await haal('/foto/'+encodeURIComponent(i))).blob()});F.start();
addEventListener('keydown',e=>{if(e.key==='ArrowRight')F.volgende()});
})();
