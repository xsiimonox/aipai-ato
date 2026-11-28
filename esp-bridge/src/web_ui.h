// Generiert mit tools/embed_web.py; Quelle: panel/ato.js
#pragma once
#include <pgmspace.h>
const char ATO_HTML[] PROGMEM = R"ATOHTML(<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>AiPai ATO</title><body style="margin:0"><ato-view></ato-view>
<script type="module">
import '/ato.js';
const view = document.querySelector('ato-view');
async function update() {
  try {
    const response = await fetch('/api/status', {cache:'no-store'});
    if (!response.ok) throw new Error('Status nicht verfügbar');
    const result = await response.json();
    view.model = (result.mode === "local" ? globalThis.atoLocalModel : globalThis.atoStateModel)(result.data || {}, result.available === true,
      result.age_seconds == null ? '' : `Empfangen vor ${result.age_seconds} s`);
  } catch {
    view.model = {status:'Bridge nicht erreichbar', note:'Keine aktuellen Gerätedaten.'};
  }
}
update(); setInterval(update, 10000);
</script></body></html>)ATOHTML";
const char ATO_JS[] PROGMEM = R"ATOJS(/* Gemeinsame lesende ATO-Ansicht für Home Assistant und ESP-Bridge. */
const integrationPath = '/config/integrations/integration/aipai_ato';
const fmt = value => typeof value === 'number' ? new Intl.NumberFormat('de-DE', {maximumFractionDigits:2}).format(value) : value;
const metrics = [['temperature','Temperatur'],['operation','Betrieb'],['mode','Modus'],['duration','Nachfülldauer'],['daily','Nachfüllungen heute'],['monthly','Nachfüllungen im Monat'],['clock','Geräteuhr']];

// BEGIN AQUARIUM DESIGN
const AQUARIUM_DESIGN_CSS = "/* Aquarium Studio 0.2.0. Layout and device behavior stay with each component. */\n:host {\n  --aq-background:#f3f7f8;--aq-surface:#ffffff;--aq-text:#17323a;--aq-muted:#526970;\n  --aq-accent:#087b85;--aq-on-accent:#ffffff;--aq-border:#d4e1e5;\n  --aq-success:#176b50;--aq-warning:#805000;--aq-danger:#b52e43;\n  color-scheme:light;\n}\n@media(prefers-color-scheme:dark){:host(:not([data-aquarium-theme=\"light\"])) {\n  --aq-background:#0b151b;--aq-surface:#12232c;--aq-text:#eaf3f5;--aq-muted:#a1b4bc;\n  --aq-accent:#59d6cf;--aq-on-accent:#0b151b;--aq-border:#34505c;\n  --aq-success:#76d5b0;--aq-warning:#f5c56b;--aq-danger:#ff9bab;color-scheme:dark;\n}}\n:host([data-aquarium-theme=\"dark\"]) {\n  --aq-background:#0b151b;--aq-surface:#12232c;--aq-text:#eaf3f5;--aq-muted:#a1b4bc;\n  --aq-accent:#59d6cf;--aq-on-accent:#0b151b;--aq-border:#34505c;\n  --aq-success:#76d5b0;--aq-warning:#f5c56b;--aq-danger:#ff9bab;color-scheme:dark;\n}\n:host {\n  --aq-bg:var(--primary-background-color,var(--aq-background));\n  --aq-card:var(--card-background-color,var(--aq-surface));\n  --aq-fg:var(--primary-text-color,var(--aq-text));\n  --aq-secondary:var(--secondary-text-color,var(--aq-muted));\n  --reef:var(--aq-accent);--ink:var(--aq-fg);--text:var(--aq-fg);\n  --muted:var(--aq-secondary);--sub:var(--aq-secondary);--blue:var(--aq-accent);\n  --line:var(--aq-border);--card:var(--aq-card);\n  display:block;color:var(--aq-fg);background:var(--aq-bg);\n  font:400 16px/1.5 -apple-system,BlinkMacSystemFont,\"Segoe UI\",sans-serif;\n}\n*{box-sizing:border-box}\n.app,main{background:var(--aq-bg)}\nheader,.head{background:var(--aq-bg);border-color:var(--aq-border);color:var(--aq-fg)}\nmain{max-width:1280px;margin-inline:auto}\nh1{font-size:clamp(30px,4vw,44px);line-height:1.15;letter-spacing:-.035em;font-weight:650}\nh2,.card h2,.box h2,.panel h2{font-size:18px;line-height:1.35;letter-spacing:-.015em;font-weight:650}\nh3{font-size:15px}.eyebrow,.brand small{color:var(--aq-accent);font-size:13px;letter-spacing:.1em}\np,small,footer,.muted,.subtle,.intro,.section-note,.hero-caption,\n.metric small,.metric-head,.metric-foot,.value small,.metric .value small,\n.toolbar label,.field,.range,.range-label,.active-scene,.chart h3 small,\n.dial small,.dial-inner small,.range-row small,.mode-note span,.firmware-lamp dt{\n  color:var(--aq-secondary);font-size:13px;line-height:1.5;\n}\n.card,.panel,.box,.metric,.editor,article,ha-card,.control-tile,.summary,.transfer-card{\n  color:var(--aq-fg);background:var(--aq-card);border:1px solid var(--aq-border);\n  border-radius:16px;box-shadow:none;backdrop-filter:none;\n}\n.metric:before{background:var(--aq-accent)}\n.value,.aq-value,.dial b,.dial-value,.summary-number{color:var(--aq-fg);font-variant-numeric:tabular-nums;font-weight:650}\n.value{font-size:36px;letter-spacing:-.025em}.summary .eyebrow{color:var(--aq-accent)}.summary .subtle{color:var(--aq-secondary)}\nbutton,select,input:not([type=range]):not([type=checkbox]):not([type=radio]){\n  min-height:44px;border:1px solid var(--aq-border);border-radius:10px;\n  background:var(--aq-card);color:var(--aq-fg);font:inherit;padding:10px 14px;\n}\nbutton{font-size:14px;font-weight:600;box-shadow:none}\nbutton:hover:enabled{background:var(--aq-bg);border-color:var(--aq-accent);transform:none}\nbutton.primary,.tabs button[aria-pressed=true],.tabs .selected,.period .active{\n  color:var(--aq-on-accent);background:var(--aq-accent);border-color:var(--aq-accent);box-shadow:none;\n}\nbutton.primary:hover:enabled{color:var(--aq-on-accent);background:var(--aq-accent)}\n.secondary,.tabs,.period{background:var(--aq-bg);border-color:var(--aq-border)}\n.tabs button{color:var(--aq-secondary);background:transparent}\n.tabs button[aria-pressed=true],.tabs button.selected{color:var(--aq-on-accent);background:var(--aq-accent)}\nnav{border-color:var(--aq-border)}nav .active{color:var(--aq-accent);border-color:var(--aq-accent)}\n.point-list button[aria-pressed=true]{background:var(--aq-bg);color:var(--aq-accent);border-color:var(--aq-accent)}\nbutton:disabled,select:disabled,input:disabled{opacity:.55;cursor:not-allowed}\n:focus-visible,input:focus-visible,select:focus-visible,button:focus-visible,summary:focus-visible{\n  outline:3px solid var(--aq-accent);outline-offset:3px;\n}\ninput[type=range]{accent-color:var(--c,var(--aq-accent));min-height:44px}\n:host(jebao-studio-panel) input[type=range]{height:44px;background:transparent}\n:host(jebao-studio-panel) input[type=range]::-webkit-slider-runnable-track{height:5px;border-radius:8px;background:linear-gradient(90deg,var(--aq-accent) var(--value),var(--aq-border) var(--value))}\n:host(jebao-studio-panel) input[type=range]::-webkit-slider-thumb{margin-top:-7.5px}\n:host(jebao-studio-panel) input[type=range]::-moz-range-track{height:5px;border-radius:8px;background:var(--aq-border)}\ninput[type=checkbox],input[type=radio]{accent-color:var(--aq-accent)}\n.control-label,.range-label,.mode-picker{color:var(--aq-fg)}\n.control-label output,.control-label>span:last-child{color:var(--aq-accent)}\n.pill,.tag,.badge,.status,.mode-note,.studio-item,.metric,.entity-code,details,.group-member{\n  background:var(--aq-card);border-color:var(--aq-border);color:var(--aq-fg);\n}\n.pill.live,.status,.mode-note strong,.entity-code{color:var(--aq-accent)}\n.group-member:has(:checked){background:var(--aq-bg);border-color:var(--aq-accent)}\n.notice,.offline-note,.update-note,.empty{background:var(--aq-bg);border-color:var(--aq-border);color:var(--aq-secondary)}\n.notice:not(:empty){background:var(--aq-bg);border-color:var(--aq-warning);color:var(--aq-warning)}\n.danger,.destructive,.error,.notice.error,.log .error{background:var(--aq-card);color:var(--aq-danger);border-color:var(--aq-danger)}\n.disabled-note,.log .warning{color:var(--aq-warning)!important}\n.dial{background:conic-gradient(from 225deg,var(--aq-accent) calc(var(--level)*2.7deg),var(--aq-border) 0deg,var(--aq-border) 270deg,transparent 270deg)}\n.dial:before{background:var(--aq-card)}.track{background:var(--aq-border)}\n.grid line{stroke:var(--aq-border)}.grid text,.axis text{fill:var(--aq-secondary)}\n.range,.legend,.log time,.firmware-lamp summary small{font-size:13px;color:var(--aq-secondary)}\n.log,.log li,.control-area,.mode-picker,.chart,.edit-grid,.slider,.save-actions,.firmware-lamp .fw-detail{border-color:var(--aq-border)}\n.transfer-overlay{background:color-mix(in srgb,var(--aq-background) 88%,transparent)}\n.transfer-card p{color:var(--aq-secondary)}.transfer-spinner{border-color:var(--aq-border);border-top-color:var(--aq-accent)}\n.empty-chart,.bottom p,.bottom small,.wave-note,footer,.field,.check,.device label,.toolbar label{font-size:13px}\nsummary{min-height:44px;align-content:center;color:var(--aq-fg)}\ndetails.actions{display:block}\n@media(max-width:599px){main{padding-inline:16px}.card,.panel,.box,.metric,.editor,article{padding:16px;border-radius:16px}.form-grid{grid-template-columns:minmax(0,1fr)}}\n@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important;scroll-behavior:auto!important}}\n";
function aquariumTheme(host, hass) {
  if (typeof hass?.themes?.darkMode === 'boolean') {
    host.setAttribute?.('data-aquarium-theme', hass.themes.darkMode ? 'dark' : 'light');
  } else {
    host.removeAttribute?.('data-aquarium-theme');
  }
}
// END AQUARIUM DESIGN

class AtoView extends HTMLElement {
  constructor() { super(); this.attachShadow({mode:'open'}); }
  set model(model) {
    const root = this.shadowRoot;
    this._model = model;
    root.innerHTML = `<style>
      :host{--bg:#f3f7f8;--surface:#fff;--ink:#17323a;--muted:#526970;--accent:#087b85;--line:#d4e1e5;display:block;background:var(--primary-background-color,var(--bg));color:var(--primary-text-color,var(--ink));font:16px/1.5 system-ui;min-height:100vh;color-scheme:light}
      @media(prefers-color-scheme:dark){:host(:not([data-theme=light])){--bg:#0b151b;--surface:#12232c;--ink:#eaf3f5;--muted:#a1b4bc;--accent:#59d6cf;--line:#34505c;color-scheme:dark}}
      :host([data-theme=dark]){--bg:#0b151b;--surface:#12232c;--ink:#eaf3f5;--muted:#a1b4bc;--accent:#59d6cf;--line:#34505c;color-scheme:dark}
      *{box-sizing:border-box}main{max-width:1120px;margin:auto;padding:32px 24px}header{display:flex;gap:16px;justify-content:space-between;align-items:center;flex-wrap:wrap;margin-bottom:24px}
      h1{font-size:32px;line-height:1.2;margin:4px 0}h2{font-size:18px;margin:0 0 8px}.eyebrow{color:var(--accent);font-size:13px;text-transform:uppercase;letter-spacing:.1em}
      .status{padding:8px 16px;border:1px solid var(--divider-color,var(--line));border-radius:24px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
      article,.setup,.chart{background:var(--card-background-color,var(--surface));border:1px solid var(--divider-color,var(--line));border-radius:16px;padding:24px}
      article:first-child{grid-column:span 2}.value{font-size:32px;line-height:1.2;overflow-wrap:anywhere;font-variant-numeric:tabular-nums;margin:16px 0}.value.primary{font-size:48px}
      small,.note,.updated{color:var(--secondary-text-color,var(--muted));font-size:13px}.updated{margin-top:8px}.note{margin-top:24px}.setup{max-width:760px}.setup h2{font-size:24px}
      a,select{font:inherit;min-height:44px;border-radius:10px;padding:10px 16px}a{display:inline-block;background:var(--accent);color:var(--card-background-color,var(--surface));text-decoration:none;font-weight:600}
      a:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid var(--accent);outline-offset:3px}.chart{margin-top:24px}.chart-head{display:flex;gap:16px;justify-content:space-between;align-items:center;flex-wrap:wrap}
      select{color:inherit;background:var(--card-background-color,var(--surface));border:1px solid var(--divider-color,var(--line))}svg{display:block;width:100%;height:auto;margin-top:16px;color:var(--accent)}svg text{fill:var(--secondary-text-color,var(--muted));font-size:12px}
      summary{min-height:44px;align-content:center;cursor:pointer}.limits{margin-top:24px;color:var(--secondary-text-color,var(--muted));font-size:13px}p{overflow-wrap:anywhere}.hidden{display:none}
      @media(max-width:700px){main{padding:24px 16px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}article:first-child{grid-column:span 2}}
      @media(max-width:420px){.grid{grid-template-columns:1fr}article:first-child{grid-column:auto}article,.setup,.chart{padding:16px}}
    ${AQUARIUM_DESIGN_CSS}:host{--accent:var(--aq-accent);--surface:var(--aq-card)}</style><main><header><div><div class="eyebrow">Nachfüllanlage</div><h1></h1><div class="updated"></div></div><div class="status" role="status"></div></header>
      <section class="setup hidden"><h2>Deine ATO ist noch nicht verbunden</h2><p class="setup-note"></p><a class="setup-link">ATO verbinden</a><p class="setup-help"></p></section>
      <div class="grid"></div><section class="chart hidden"><div class="chart-head"><h2>Nachfüllungen pro Tag</h2><select aria-label="Monat auswählen"></select></div><div class="plot"></div><small>Gezählte Vorgänge, keine Liter. Die Monatsreihen enthalten keine eigene Jahresangabe.</small></section>
      <p class="note"></p><details class="limits"><summary>Was wird angezeigt?</summary><p>Diese Ansicht liest die ATO. Die Nachfüllautomatik bleibt im Originalgerät. Pumpenlauf und Flüssigkeitsstand werden nicht eindeutig zurückgemeldet; daraus werden keine Zustände abgeleitet. Temperatur wie in der App, Einheit noch nicht unabhängig bestätigt. Keine Fernbedienung der Pumpe oder automatische Uhrkorrektur.</p></details>
    </main>`;
    root.querySelector('h1').textContent = model.name || 'AiPai ATO';
    root.querySelector('.status').textContent = model.status;
    root.querySelector('.updated').textContent = model.updated || '';
    root.querySelector('.note').textContent = model.note || '';
    if (model.setup) {
      root.querySelector('.setup').classList.remove('hidden');
      root.querySelector('.setup-note').textContent = model.setup;
      root.querySelector('.setup-link').href = integrationPath;
      root.querySelector('.setup-help').textContent = 'Unter Geräte & Dienste beim vorhandenen AiPai-ATO-Eintrag das Menü öffnen und „Neu konfigurieren“ wählen. Deine ATO-Seriennummer und der Gerätezugang werden einmalig benötigt; danach kommen die Werte automatisch.';
    }
    const keys = model.setup ? [] : model.local ? [['local_status','Lokale Erreichbarkeit'],['model_name','Modell'],['address','Netzwerkadresse']] : model.legacy ? [['pump','Vorhandener Pumpensensor'],['liquid','Vorhandener Flüssigkeitssensor'],['temperature','Vorhandener Temperatursensor']] : metrics;
    for (const [key,label] of keys) {
      const item=model[key] || {};
      const card=document.createElement('article'); card.dataset.metric=key;
      const title=document.createElement('h2');title.textContent=label;
      const value=document.createElement('p');value.className='value'+(key==='temperature'?' primary':'');value.textContent=item.value ?? '—';
      const detail=document.createElement('small');detail.textContent=item.detail || 'Kein aktueller Wert';
      card.append(title,value,detail);root.querySelector('.grid').append(card);
    }
    const history=Object.fromEntries(Object.entries(model.history || {}).filter(([key,counts])=>/^m([1-9]|1[0-2])$/.test(key)&&Array.isArray(counts)&&counts.length===31&&counts.every(n=>Number.isSafeInteger(n)&&n>=0)));
    const months=Object.keys(history).sort((a,b)=>Number(a.slice(1))-Number(b.slice(1)));
    if (months.length) {
      root.querySelector('.chart').classList.remove('hidden');
      const select=root.querySelector('select');
      for (const key of months) {
        const option=document.createElement('option');option.value=key;option.textContent=new Intl.DateTimeFormat('de-DE',{month:'long'}).format(new Date(2020,Number(key.slice(1))-1,1));select.append(option);
      }
      select.value=months.includes(this._month)?this._month:(months.includes(model.currentMonth)?model.currentMonth:months.at(-1));
      const draw=()=>{this._month=select.value;this.drawChart(history[select.value]);};
      select.addEventListener('change',draw);draw();
    }
  }
  drawChart(values) {
    const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 640 200');svg.setAttribute('role','img');svg.setAttribute('aria-label','Tageszähler des gewählten Monats');
    const max=Math.max(1,...values);
    const make=(tag,attrs,text)=>{const el=document.createElementNS(ns,tag);for(const [key,value] of Object.entries(attrs))el.setAttribute(key,String(value));if(text!=null)el.textContent=String(text);svg.append(el);};
    make('line',{x1:38,y1:170,x2:628,y2:170,stroke:'currentColor','stroke-opacity':.3});
    values.forEach((value,i)=>{const h=value/max*138;make('rect',{x:42+i*18.8,y:170-h,width:12,height:h,rx:3,fill:'currentColor'});});
    for (const day of [1,7,14,21,31]) make('text',{x:48+(day-1)*18.8,y:192,'text-anchor':'middle'},day);
    make('text',{x:4,y:28},fmt(max));make('text',{x:18,y:174},'0');
    this.shadowRoot.querySelector('.plot').replaceChildren(svg);
  }
}
customElements.define('ato-view',AtoView);

globalThis.atoStateModel=(data={},available=false,ageText='')=>{
  const field=(key,detail,suffix='')=>({value:available&&data[key]!=null?`${fmt(data[key])}${suffix}`:'—',detail:available?detail:'Keine aktuelle Geräteantwort'});
  return {name:'AiPai ATO',status:available?'Verbunden':'Keine aktuelle Verbindung',updated:ageText,
    note:available?'Werte werden automatisch aus deiner ATO gelesen.':'Die letzte Geräteantwort fehlt oder ist veraltet. Internetverbindung und ATO-Einrichtung prüfen.',
    temperature:field('temperature','Temperaturwert wie in der App'),operation:field('operation','Freigabe der Automatik, keine Pumpenlaufmeldung'),mode:field('mode','Im Gerät eingestellt'),duration:field('duration','Eingestellte Dauer pro Nachfüllvorgang',' s'),
    clock:field('device_clock','Gerätezeit; Zeitzone nicht bestätigt'),daily:field('daily_count','Am Gerätetag; im traditionellen Modus nicht gezählt'),monthly:field('monthly_count','Summe der gemeldeten Tageszähler'),
    history:available?data.history:{},currentMonth:data.device_clock?'m'+Number(data.device_clock.slice(5,7)):null};
};

globalThis.atoLocalModel=(data={},available=false,updated='')=>({
  name:'AiPai ATO',local:true,status:available?'Im Netzwerk erkannt':'Lokal nicht erreichbar',updated,
  local_status:{value:available?'Erreichbar':'—',detail:'Identität direkt aus der ATO gelesen'},
  model_name:{value:data.identity?.model||'—',detail:'Vom Gerät gemeldet'},
  address:{value:data.identity?.host||'—',detail:'Zuletzt bestätigte lokale Adresse'},
  note:'Kein AiPai-Konto und keine Internetverbindung für diese Erkennung erforderlich. Temperatur und Nachfüllzähler sind über den belegten LAN-Pfad noch nicht verfügbar. Ein erkanntes Gerät bedeutet hier keine ausgelesenen Messwerte.',
});

class AipaiAtoPanel extends HTMLElement {
  constructor(){super();this.attachShadow({mode:'open'});}
  connectedCallback(){this._timer=setInterval(()=>{if(this._hass)this.render(this._hass);},10000);}
  disconnectedCallback(){clearInterval(this._timer);}
  set hass(hass){aquariumTheme(this, hass);this._hass=hass;this.render(hass);}
  render(hass){
    const previous=new Map([...this.shadowRoot.querySelectorAll('ato-view')].map(view=>[view.dataset.entry,view._month]));
    this.shadowRoot.replaceChildren();
    const entries=Object.values(hass.states).filter(state=>state.attributes.ato_project==='aipai_ato');
    const append=(model,id)=>{const view=document.createElement('ato-view');aquariumTheme(view,hass);view.dataset.entry=id;view._month=previous.get(id);if(typeof hass.themes?.darkMode==='boolean')view.setAttribute('data-theme',hass.themes.darkMode?'dark':'light');view.model=model;this.shadowRoot.append(view);};
    const localEntries = new Map(entries
      .filter(({attributes}) => attributes.ato_connection === 'local' && attributes.ato_entry_id)
      .map(entry => [entry.attributes.ato_entry_id, entry]));
    const withCloud = new Set(entries
      .filter(({attributes}) => attributes.ato_connection === 'cloud' && attributes.ato_entry_id)
      .map(({attributes}) => attributes.ato_entry_id));
    const isCurrent = ({attributes}) => {
      const age = Date.now() - Date.parse(attributes.ato_data?.received_at);
      return hass.connected !== false && attributes.ato_available === true && age >= 0 && age < 120000;
    };
    for(const entry of entries){
      if(entry.attributes.ato_connection==='local'){
        const id = entry.attributes.ato_entry_id;
        if (withCloud.has(id)) continue;
        const model = globalThis.atoLocalModel(entry.attributes.ato_data || {}, isCurrent(entry));
        model.note += ' Messwerte kannst du unter „Geräte & Dienste → AiPai ATO → Neu konfigurieren“ ergänzen.';
        append({...model, name:entry.attributes.ato_name}, id || entry.entity_id);
        continue;
      }
      if(entry.attributes.ato_connection==='cloud'){
        const data=entry.attributes.ato_data||{},age=Date.now()-Date.parse(data.received_at);
        const available = isCurrent(entry);
        const received=Number.isFinite(age)?`Letzte Antwort: ${new Intl.DateTimeFormat('de-DE',{hour:'2-digit',minute:'2-digit',second:'2-digit'}).format(new Date(data.received_at))}`:'';
        const id = entry.attributes.ato_entry_id;
        const model = globalThis.atoStateModel(data, available, received);
        const local = localEntries.get(id);
        if (local) {
          model.status = (isCurrent(local) ? 'LAN erreichbar' : 'LAN nicht erreichbar')
            + (available ? ' · MQTT-Messwerte aktuell' : ' · MQTT-Messwerte nicht verfügbar');
          model.note = 'Die Geräteidentität wird im LAN geprüft. Die Messwerte kommen über den AiPai-Broker.';
        }
        append({...model, name:entry.attributes.ato_name}, id || entry.entity_id);
        continue;
      }
      const sources=entry.attributes.ato_sources||{},configured=Object.values(sources).some(Boolean);
      const model={name:entry.attributes.ato_name,status:configured?'Vorhandene Sensoren':'Noch nicht verbunden',legacy:true,note:'Dieser ältere Eintrag zeigt nur bereits vorhandene HA-Sensoren. Er baut selbst keine Verbindung zur ATO auf.'};
      if(!configured)model.setup='Dieser Eintrag wurde als reine Anzeige angelegt. Es sind keine Sensoren zugeordnet und noch keine ATO-Verbindungsdaten gespeichert. Verbinde jetzt deine Nachfüllanlage, damit ihre Werte automatisch erscheinen.';
      for(const [role,id] of Object.entries(sources)){
        const state=hass.states[id],valid=state&&!['unknown','unavailable'].includes(state.state);
        model[role]={value:valid?`${state.state}${state.attributes.unit_of_measurement?' '+state.attributes.unit_of_measurement:''}`:'—',detail:!id?'Nicht zugeordnet':!valid?'Nicht verfügbar':state.attributes.friendly_name||id};
      }
      append(model,entry.entity_id);
    }
    if(!entries.length)append({status:'Noch nicht verbunden',setup:'Füge deine Nachfüllanlage über Geräte & Dienste hinzu. Nach erfolgreicher Verbindung werden ihre Werte hier automatisch angezeigt.'},'new');
  }
}
customElements.define('aipai-ato-panel',AipaiAtoPanel);
)ATOJS";
