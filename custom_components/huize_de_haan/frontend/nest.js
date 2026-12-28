// Pagina voor het Nest-scherm: verbinding met Home Assistant en het dashboard Ons huis.
(function(){
var sinds=0,N=window.NEST,C=N.config.instellingen,fout='',E=null,hass=null,ws=null,id=1,wacht={},subs={},S=null,open=false;
function meld(){return fetch('/api/huize_de_haan/nest_teken',{method:'POST',headers:{Authorization:'Bearer '+N.sleutel,'Content-Type':'application/json'},body:JSON.stringify({versie:N.versie,browser:navigator.userAgent.slice(-200),fout:fout||(E&&open?'':'Nog geen verbinding'),scherm:E&&E.S?E.S.scherm:''})}).then(function(r){if(!r.ok)throw Error(r.status);return r.json()}).then(function(j){N.sleutel=j.sleutel}).catch(function(){})}
window.addEventListener('error',function(e){if((!E||Date.now()-sinds<8000)&&e.message&&(e.filename||'').indexOf('ons-huis')>=0||!E&&e.message){fout=e.message+' '+(e.filename||'').split('/').pop()+':'+e.lineno;meld()}});
window.addEventListener('unhandledrejection',function(e){if(!E){fout='Belofte: '+(e.reason&&e.reason.message||e.reason);meld()}});

function stuur(m){return new Promise(function(ok,nee){if(!open){nee(Error('Geen verbinding'));return}var i=++id;m=Object.assign({},m,{id:i});wacht[i]={ok:ok,nee:nee};ws.send(JSON.stringify(m))})}
function abonneer(s){if(!open)return Promise.resolve();var i=++id;s.id=i;return new Promise(function(ok,nee){wacht[i]={ok:ok,nee:nee};subs[i]=s;ws.send(JSON.stringify(Object.assign({},s.m,{id:i})))})}
var lijst=[];
function volg(f,m){var s={f:f,m:m};lijst.push(s);return abonneer(s).then(function(){return function(){lijst=lijst.filter(function(x){return x!==s});delete subs[s.id];return stuur({type:'unsubscribe_events',subscription:s.id}).catch(function(){})}})}

function ids(){var u={'sun.sun':1,'sensor.huize_de_haan_stroomprijs':1};(function loop(x){if(typeof x==='string'){if(/^[a-z_]+\.[a-z0-9_]+$/.test(x)&&!/\.jpg$/.test(x))u[x]=1}else if(x&&typeof x==='object')Object.keys(x).forEach(function(k){loop(x[k])})})(C||{});return Object.keys(u)}
function standen(e){var n=Object.assign({},S||{});
 if(e.a)Object.keys(e.a).forEach(function(k){n[k]={entity_id:k,state:e.a[k].s,attributes:e.a[k].a||{}}});
 if(e.r)e.r.forEach(function(k){delete n[k]});
 if(e.c)Object.keys(e.c).forEach(function(k){if(!n[k])return;var p=e.c[k]['+']||{},m=e.c[k]['-']||{},a=Object.assign({},n[k].attributes,p.a||{});(m.a||[]).forEach(function(x){delete a[x]});n[k]={entity_id:k,state:p.s===undefined?n[k].state:p.s,attributes:a}});
 S=n;hass=Object.assign({},hass,{states:S});if(E)E.hass=hass;else toon()}
function toon(){if(toon.bezig)return;toon.bezig=true;customElements.whenDefined('ons-huis-scherm').then(function(){E=document.createElement('ons-huis-scherm');E.setAttribute('nest','');if((N.scherm==='glas'||N.scherm==='paars')&&E.S)E.S.scherm=N.scherm;E.narrow=false;E.hass=hass;E.panel={config:N.config};sinds=Date.now();fout='';document.getElementById('w').remove();document.body.appendChild(E);setTimeout(meld,300)})}

function api(m,p,d){return fetch('/api/'+p,{method:m,headers:{Authorization:'Bearer '+N.sleutel,'Content-Type':'application/json'},body:d?JSON.stringify(d):undefined}).then(function(r){if(!r.ok)throw Error(r.status);return r.json()})}
hass={states:{},dockedSidebar:'docked',callApi:api,callWS:stuur,
 fetchWithAuth:function(u){return fetch(u,{headers:{Authorization:'Bearer '+N.sleutel}})},
 callService:function(d,s,v,t){return stuur({type:'call_service',domain:d,service:s,service_data:v||{},target:t})},
 connection:{subscribeMessage:volg}};

function verbind(){ws=new WebSocket((location.protocol==='https:'?'wss://':'ws://')+location.host+'/api/websocket');
 ws.onmessage=function(b){var l=JSON.parse(b.data);(Array.isArray(l)?l:[l]).forEach(function(m){
  if(m.type==='auth_required')ws.send(JSON.stringify({type:'auth',access_token:N.sleutel}));
  else if(m.type==='auth_ok'){open=true;subs={};lijst.forEach(function(s){abonneer(s).catch(function(){})})}
  else if(m.type==='event'){var s=subs[m.id];if(s)s.f(m.event)}
  else if(m.type==='result'){var w=wacht[m.id];delete wacht[m.id];if(w)m.success?w.ok(m.result):w.nee(Error(m.error&&m.error.message))}
  else if(m.type==='pong'){leeft=Date.now()}})};
 ws.onclose=function(){open=false;Object.keys(wacht).forEach(function(k){wacht[k].nee(Error('Verbinding weg'))});wacht={};setTimeout(verbind,4000)}}
var leeft=0;setInterval(function(){if(!open)return;if(leeft&&Date.now()-leeft>95000){leeft=0;ws.close();return}if(!leeft)leeft=Date.now();ws.send(JSON.stringify({type:'ping',id:++id}))},30000);
lijst.push({f:standen,m:{type:'subscribe_entities',entity_ids:ids()}});verbind();
var x=document.createElement('script');x.type='module';x.src=N.script;x.onerror=function(){fout='Scherm laadt niet';meld()};document.head.appendChild(x);
setInterval(meld,60000);

// Zonder dit sluit een Nest-scherm de pagina na tien minuten. Zelfde aanpak als Home Assistant Cast.
if(navigator.userAgent.indexOf('CrKey')>=0){var g=document.createElement('script');g.src='https://www.gstatic.com/cast/sdk/libs/caf_receiver/v3/cast_receiver_framework.js';
 g.onload=function(){try{var F=cast.framework,c=F.CastReceiverContext.getInstance(),p=c.getPlayerManager(),m=document.createElement('cast-media-player');m.style.display='none';document.body.appendChild(m);
  new MutationObserver(function(){var t=document.querySelector('touch-controls');if(t)t.remove();[].forEach.call(document.body.children,function(d){if(d.tagName==='DIV'&&d.innerHTML.indexOf('--cast-controls')>=0)d.remove()})}).observe(document.body,{childList:true,subtree:true});
  var wakker=function(){try{var l=new F.messages.LoadRequestData();l.autoplay=true;l.requestId=0;l.media=new F.messages.MediaInformation();l.media.contentId='https://cast.home-assistant.io/images/google-nest-hub.png';l.media.contentType='image/jpeg';l.media.streamType='NONE';l.media.metadata=new F.messages.GenericMediaMetadata();l.media.metadata.title='Ons huis';p.load(l)}catch(e){}setTimeout(wakker,540000)};
  c.addEventListener(F.system.EventType.READY,wakker);var o=new F.CastReceiverOptions();o.disableIdleTimeout=true;o.statusText='Ons huis';c.start(o)}catch(e){}};document.head.appendChild(g)}
})();
