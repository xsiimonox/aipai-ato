// Ausschließlich synthetische Zustände; kein Zugriff auf Aquarium oder HA.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
(async()=>{
 const browser=await chromium.launch({headless:true});
 try{
  const page=await browser.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',r=>r.abort());
  await page.setContent('<html lang="de"><body style="margin:0"><aipai-ato-panel></aipai-ato-panel></body></html>');
  await page.addScriptTag({path:path.resolve(__dirname,'../custom_components/aipai_ato/panel/ato.js')});
  await page.evaluate(()=>{
   window.mock={states:{'sensor.fixture':{entity_id:'sensor.fixture',attributes:{ato_project:'aipai_ato',ato_name:'Simulation · ATO',ato_sources:{pump:null,liquid:null,temperature:null}}}}};
   document.querySelector('aipai-ato-panel').hass=window.mock;
  });
  assert.match(await page.locator('.setup-note').textContent(),/noch keine ATO-Verbindungsdaten/);
  assert.equal(await page.locator('.value').count(),0);
  assert.equal(await page.locator('.setup-link').getAttribute('href'),'/config/integrations/integration/aipai_ato');
  assert.equal(await page.locator('button').count(),0);
  await page.evaluate(()=>{
   window.mock.states['sensor.fixture'].attributes.ato_name='<img src=x onerror=alert(1)>';
   document.querySelector('aipai-ato-panel').hass=window.mock;
  });
  assert.equal(await page.locator('img').count(),0);
  await page.evaluate(()=>{document.querySelector('aipai-ato-panel').hass={states:{}};});
  assert.match(await page.locator('.setup-note').textContent(),/Geräte & Dienste/);
  await page.evaluate(()=>{
   window.mock={themes:{darkMode:false},states:{'sensor.cloud':{entity_id:'sensor.cloud',state:'Freigegeben',attributes:{ato_project:'aipai_ato',ato_connection:'cloud',ato_available:true,ato_name:'Simulation · ATO',ato_data:{temperature:24.5,operation:'Freigegeben',mode:'Timer',duration:30,received_at:new Date().toISOString(),device_clock:'2026-11-28 01:30',daily_count:2,monthly_count:20,history:{m10:Array.from({length:31},(_,i)=>i),m11:Array.from({length:31},(_,i)=>31-i)}}}}}};
   document.querySelector('aipai-ato-panel').hass=window.mock;
  });
  assert.equal(await page.locator('[data-metric=temperature] .value').textContent(),'24,5');
  assert.equal(await page.locator('[data-metric=operation] .value').textContent(),'Freigegeben');
  assert.equal(await page.locator('.status').textContent(),'Verbunden');
  assert.equal(await page.locator('svg rect').count(),31);
  await page.locator('select').selectOption('m10');
  await page.evaluate(()=>{document.querySelector('aipai-ato-panel').hass=window.mock;});
  assert.equal(await page.locator('select').inputValue(),'m10');
  for(const width of [320,390,768,1440])for(const darkMode of [false,true]){
   await page.setViewportSize({width,height:1000});
   await page.evaluate(dark=>{window.mock.themes.darkMode=dark;document.querySelector('aipai-ato-panel').hass=window.mock;},darkMode);
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`Überlauf bei ${width}`);
   assert.equal(await page.locator('ato-view').getAttribute('data-theme'),darkMode?'dark':'light');
  }
  await page.evaluate(()=>{
   window.localMock={states:{'sensor.local':{entity_id:'sensor.local',attributes:{ato_project:'aipai_ato',ato_connection:'local',ato_available:true,ato_name:'Simulation · W01',ato_data:{local_status:'Erkannt',identity:{host:'10.0.0.7',model:'W01'},received_at:new Date().toISOString()}}}}};
   document.querySelector('aipai-ato-panel').hass=window.localMock;
  });
  assert.equal(await page.locator('.status').textContent(),'Im Netzwerk erkannt');
  assert.equal(await page.locator('[data-metric=temperature]').count(),0);
  assert.match(await page.locator('.note').textContent(),/noch nicht verfügbar/);
  await page.evaluate(()=>{document.querySelector('aipai-ato-panel').hass=window.mock;});
  await page.evaluate(() => {
   const cloud = window.mock.states['sensor.cloud'];
   const local = window.localMock.states['sensor.local'];
   cloud.attributes.ato_entry_id = local.attributes.ato_entry_id = 'fixture-combined';
   document.querySelector('aipai-ato-panel').hass = {states:{cloud, local}};
  });
  assert.equal(await page.locator('ato-view').count(), 1);
  assert.equal(await page.locator('.status').textContent(), 'LAN erreichbar · MQTT-Messwerte aktuell');
  await page.evaluate(() => {
   const cloud = window.mock.states['sensor.cloud'];
   cloud.attributes.ato_available = false;
   document.querySelector('aipai-ato-panel').hass = {states:{cloud, local:window.localMock.states['sensor.local']}};
  });
  assert.equal(await page.locator('.status').textContent(), 'LAN erreichbar · MQTT-Messwerte nicht verfügbar');
  await page.evaluate(() => {
   window.mock.states['sensor.cloud'].attributes.ato_available = true;
   document.querySelector('aipai-ato-panel').hass = window.mock;
  });
  if(process.env.ATO_PREVIEWS){
   fs.mkdirSync(process.env.ATO_PREVIEWS,{recursive:true});
   await page.screenshot({path:path.join(process.env.ATO_PREVIEWS,'desktop-dark.png'),fullPage:true});
   await page.setViewportSize({width:390,height:1000});
   await page.screenshot({path:path.join(process.env.ATO_PREVIEWS,'mobile-dark.png'),fullPage:true});
  }
  for(const changes of [{received_at:new Date(Date.now()-180000).toISOString()},{received_at:new Date().toISOString(),available:false}]){
   await page.evaluate(change=>{
    window.mock.states['sensor.cloud'].attributes.ato_data.received_at=change.received_at;
    window.mock.states['sensor.cloud'].attributes.ato_available=change.available!==false;
    document.querySelector('aipai-ato-panel').hass=window.mock;
   },changes);
   assert.ok((await page.locator('.value').allTextContents()).every(v=>v==='—'));
   assert.equal(await page.locator('svg rect').count(),0);
  }
  assert.deepEqual(errors,[]);
  console.log('ATO: Einrichtungshinweis, reale Verbindung, Diagramm/Monatswahl, Ausfall, Text-Escaping und 8 Theme-/Breitenkombinationen geprüft. Nur Simulation.');
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
