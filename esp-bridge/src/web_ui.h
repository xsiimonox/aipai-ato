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
    view.model = globalThis.atoStateModel(result.data || {}, result.available === true,
      result.age_seconds == null ? '' : `Empfangen vor ${result.age_seconds} s`);
  } catch {
    view.model = {status:'Bridge nicht erreichbar', note:'Keine aktuellen Gerätedaten.'};
  }
}
update(); setInterval(update, 10000);
</script></body></html>)ATOHTML";
const char ATO_JS[] PROGMEM = R"ATOJS(/* Gemeinsame ATO-Ansicht für HA und ESP-Bridge, Designziel 0.1.0. */
class AtoView extends HTMLElement {
  constructor() { super(); this.attachShadow({mode: "open"}); }
  set model(model) {
    const root = this.shadowRoot;
    root.innerHTML = `<style>
      :host{display:block;font:16px system-ui;color:var(--primary-text-color,#17323a);background:var(--primary-background-color,#f3f7f8);min-height:100vh}
      main{max-width:1000px;margin:auto;padding:24px}h1{font-size:28px}p{line-height:1.5}
      .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px}
      article{background:var(--card-background-color,#fff);border:1px solid var(--divider-color,#ccdadd);border-radius:16px;padding:24px}
      h2{font-size:18px;margin-top:0}.value{font-size:32px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
      small{font-size:13px;color:var(--secondary-text-color,#526970)}button{min-height:44px;padding:8px 16px;margin:4px;border-radius:8px}
      @media(max-width:599px){main{padding:16px}.grid{grid-template-columns:1fr}}
    </style><main><h1></h1><p class="status"></p><div class="grid"></div><p class="note"></p>
      <details><summary>Zähler nach Monaten</summary><div class="history"></div></details>
      <p>Pumpenaktionen: Nicht freigegeben. Gerätebestätigung und Schutzverhalten fehlen.</p>
      <button disabled>Nachfüllen starten</button><button disabled>Stoppen</button><button disabled>Wiederanlauf</button>
      </main>`;
    root.querySelector("h1").textContent = model.name || "Nachfüllanlage";
    root.querySelector(".status").textContent = model.status;
    root.querySelector(".note").textContent = model.note || "";
    const grid = root.querySelector(".grid");
    for (const [key, label] of [["pump","Pumpe"],["liquid","Flüssigkeitssensor"],["temperature","Temperatur"],
      ...((model.operation || model.mode) ? [["operation","Betriebsfreigabe"],["mode","Betriebsmodus"],
        ["duration","Nachfülldauer"],["clock","Geräteuhr"],["daily","Nachfüllungen am Gerätetag"],["monthly","Nachfüllungen im Gerätemonat"]] : [])]) {
      const data = model[key] || {};
      const card = document.createElement("article");
      const title = document.createElement("h2"); title.textContent = label;
      const value = document.createElement("p"); value.className = "value";
      value.textContent = data.value ?? "—";
      const detail = document.createElement("small"); detail.textContent = data.detail || "Nicht eingerichtet";
      card.append(title, value, detail); grid.append(card);
    }
    const history = root.querySelector('.history');
    const entries = Object.entries(model.history || {});
    if (!entries.length) history.textContent = 'Keine aktuellen Zählerdaten.';
    for (const [month, counts] of entries) {
      const line = document.createElement('p');
      line.textContent = `${month}: ${counts.join(', ')} · Tageszähler 1–31, keine Literangaben; Jahr nicht einzeln belegt.`;
      history.append(line);
    }
  }
}
customElements.define("ato-view", AtoView);

globalThis.atoStateModel = (data = {}, available = false, ageText = '') => {
  const fmt = value => typeof value === 'number' ? new Intl.NumberFormat('de-DE', {maximumFractionDigits:2}).format(value) : value;
  const field = (key, detail, suffix = '') => ({
    value:available && data[key] != null ? `${fmt(data[key])}${suffix}` : '—',
    detail:available ? detail : 'Keine aktuelle Leseantwort',
  });
  return {
    name:'AiPai ATO', status:available ? `MQTT-Leseantwort verfügbar · ${ageText}` : 'ATO nicht erreichbar oder nicht eingerichtet',
    note:'Lesende Cloudanbindung. Temperaturwert wie in der App; Temperatureinheit noch nicht unabhängig belegt. Betriebsfreigabe ist kein Pumpenlauf. Keine automatische Uhrkorrektur.',
    pump:{value:'—',detail:'Pumpenlauf wird nicht eindeutig gemeldet'},
    liquid:{value:'—',detail:'Kein separates Sensorfeld belegt'},
    temperature:field('temperature', 'Gerätewert mit gemeldeter Korrektur; Einheit unbestätigt'),
    operation:field('operation','isrun: Freigabe oder Sammelfehler, keine Laufmeldung'),
    mode:field('mode','Vom Gerät gemeldeter Modus'),
    duration:field('duration','Gemeldete Dauer, kein Steuerauftrag',' s'),
    clock:field('device_clock','Gerätezeit ohne belegte Zeitzone'),
    daily:field('daily_count','Gerätetag; im traditionellen Modus nicht gezählt'),
    monthly:field('monthly_count','Summe der gemeldeten 31 Tagesfelder, keine Liter'),
    history:available ? data.history : {},
  };
};

class AipaiAtoPanel extends HTMLElement {
  constructor() { super(); this.attachShadow({mode:"open"}); }
  connectedCallback() { this._timer = setInterval(() => { if (this._hass) this.render(this._hass); }, 10000); }
  disconnectedCallback() { clearInterval(this._timer); }
  set hass(hass) {
    this._hass = hass;
    this.render(hass);
  }
  render(hass) {
    this.shadowRoot.replaceChildren();
    const entries = Object.values(hass.states).filter(s => s.attributes.ato_project === "aipai_ato");
    for (const entry of entries) {
      if (entry.attributes.ato_connection === 'cloud') {
        const data = entry.attributes.ato_data || {};
        const age = Date.now() - Date.parse(data.received_at);
        const available = hass.connected !== false && entry.attributes.ato_available === true && age >= 0 && age < 120000;
        const model = globalThis.atoStateModel(data, available, `Empfangen: ${data.received_at || '—'}`);
        model.name = entry.attributes.ato_name;
        const view = document.createElement('ato-view'); view.model = model; this.shadowRoot.append(view);
        continue;
      }
      const model = {name:entry.attributes.ato_name, status:"HA-Zustände · Geräteprotokoll unbestätigt", note:"Statuswerte werden unverändert aus den zugeordneten Entitäten angezeigt. on/off ist ohne Protokollbeleg keine Bestätigung eines Pumpenlaufs oder Wasserstands."};
      for (const [role, id] of Object.entries(entry.attributes.ato_sources || {})) {
        const state = hass.states[id];
        const valid = state && !["unknown","unavailable"].includes(state.state);
        model[role] = {value:valid ? `${state.state}${state.attributes.unit_of_measurement ? " " + state.attributes.unit_of_measurement : ""}` : "—",
          detail:!id ? "Nicht eingerichtet" : !valid ? "Nicht verfügbar" : `${id} · HA-Zustand aktualisiert: ${state.last_updated}`};
      }
      const view = document.createElement("ato-view"); view.model = model; this.shadowRoot.append(view);
    }
    if (!entries.length) {
      const view = document.createElement("ato-view");
      view.model = {status:"Nicht eingerichtet", note:"AiPai ATO unter Geräte & Dienste hinzufügen."};
      this.shadowRoot.append(view);
    }
  }
}
customElements.define("aipai-ato-panel", AipaiAtoPanel);
)ATOJS";
