// Browserprüfung mit ausdrücklich simulierten HA-Zuständen, ohne Netzwerkzugriff.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');

(async () => {
  const browser = await chromium.launch({headless:true});
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.route('**/*', r => r.abort());
    await page.setContent('<html lang="de"><body style="margin:0"><aipai-ato-panel></aipai-ato-panel></body></html>');
    await page.addScriptTag({path:path.resolve(__dirname,'../custom_components/aipai_ato/panel/ato.js')});
    await page.evaluate(() => {
      window.atoMock = {states:{
        'sensor.fixture_status':{attributes:{ato_project:'aipai_ato',ato_name:'Simulation · ATO',ato_sources:{pump:'sensor.fixture_pump',liquid:'binary_sensor.fixture_liquid',temperature:'sensor.fixture_temperature'}}},
        'sensor.fixture_pump':{state:'unknown',attributes:{},last_updated:'Simulation'},
        'binary_sensor.fixture_liquid':{state:'unavailable',attributes:{},last_updated:'Simulation'},
        'sensor.fixture_temperature':{state:'24.5',attributes:{unit_of_measurement:'°C'},last_updated:'Simulation'}
      }};
      document.querySelector('aipai-ato-panel').hass = window.atoMock;
    });
    assert.deepEqual(await page.locator('.value').allTextContents(), ['—','—','24.5 °C']);
    for (const width of [320,390,1440]) {
      await page.setViewportSize({width,height:900});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      for (const button of await page.locator('button').all()) assert.ok(await button.isDisabled());
    }
    await page.evaluate(() => {
      window.atoMock.states['sensor.fixture_temperature'].state = 'unavailable';
      document.querySelector('aipai-ato-panel').hass = window.atoMock;
    });
    assert.deepEqual(await page.locator('.value').allTextContents(), ['—','—','—']);
    await page.evaluate(() => {
      window.atoMock.states['sensor.fixture_status'].attributes.ato_name = '<img src=x onerror=alert(1)>';
      document.querySelector('aipai-ato-panel').hass = window.atoMock;
    });
    assert.equal(await page.locator('img').count(),0);
    await page.evaluate(() => { document.querySelector('aipai-ato-panel').hass = {states:{}}; });
    assert.match(await page.locator('.status').textContent(), /Nicht eingerichtet/);
    await page.evaluate(() => {
      window.cloudMock = {states:{'sensor.simulation':{state:'Freigegeben',attributes:{
        ato_project:'aipai_ato',ato_connection:'cloud',ato_available:true,ato_name:'Simulation · ATO',
        ato_data:{temperature:24.5,operation:'Freigegeben',mode:'Timer',duration:30,
          received_at:new Date().toISOString(),device_clock:'2026-11-28 01:30',daily_count:2,monthly_count:20,history:{m11:[1,2,3]}}
      }}}};
      document.querySelector('aipai-ato-panel').hass=window.cloudMock;
    });
    assert.deepEqual((await page.locator('.value').allTextContents()).slice(0,4),['—','—','24,5','Freigegeben']);
    for (const width of [320,390,1440]) {
      await page.setViewportSize({width,height:900});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.evaluate(() => {
      window.cloudMock.states['sensor.simulation'].attributes.ato_data.received_at=new Date(Date.now()-180000).toISOString();
      document.querySelector('aipai-ato-panel').hass=window.cloudMock;
    });
    assert.ok((await page.locator('.value').allTextContents()).every(value=>value==='—'));
    assert.match(await page.locator('.status').textContent(),/nicht erreichbar/);
    await page.evaluate(() => {
      window.cloudMock.states['sensor.simulation'].attributes.ato_data.received_at=new Date().toISOString();
      window.cloudMock.states['sensor.simulation'].attributes.ato_available=false;
      document.querySelector('aipai-ato-panel').hass=window.cloudMock;
    });
    assert.ok((await page.locator('.value').allTextContents()).every(value=>value==='—'));
    assert.deepEqual(errors, []);
    console.log('ATO: 3 Breiten, Zuordnungs-/Cloudansicht, Ausfall/Alterung, Dezimalkomma, Text-Escaping und gesperrte Aktionen geprüft. Nur Simulation.');
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode=1; });
