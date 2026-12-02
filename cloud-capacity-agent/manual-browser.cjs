const { chromium } = require('playwright-core');
const path = require('node:path');
const { spawn } = require('node:child_process');
const readline = require('node:readline');
const prompt = require('node:readline/promises');
const sources = {
  metabase: 'https://insight.greenweb.ir/dashboard/256-cloudproducts',
  grafana: 'http://mashhad-monitoring.greenplus.cloud/d/V9C4LOcVk/openstack-resource-monitor'
};
async function run() {
  const resume = process.argv[3] === "--resume";
  const browser = await chromium.launchPersistentContext(path.join(__dirname,'internal','manual','edge-profile'), {channel:'msedge',headless:resume});
  try {
    if (!resume) {
    for (const url of Object.values(sources)) {
      const page = await browser.newPage();
      try {
        await page.goto(url,{waitUntil:'commit'});
      } catch (error) {
        console.error('باز کردن خودکار این نشانی ناموفق بود. آن را در نوار آدرس همان تب باز کنید:');
        console.error(url);
        console.error(error.message.split('\n')[0]);
      }
    }
    const terminal = prompt.createInterface({input:process.stdin,output:process.stdout});
    try {
      while (true) {
        await terminal.question('وقتی داده‌های هر دو داشبورد را در Edge دیدید، اینجا Enter بزنید. برای خروج Ctrl+C بزنید. ');
        const pages = browser.pages();
        const missing = Object.values(sources).filter(source => !pages.some(page => {
          const current = new URL(page.url());
          const expected = new URL(source);
          return current.origin === expected.origin && current.pathname === expected.pathname;
        }));
        if (!missing.length) break;
        console.error('هنوز این داشبورد در تب‌های این پنجره پیدا نشد:', missing.join('\n'));
      }
    }
    finally { terminal.close(); }
    }
    const child = spawn(process.argv[2],['-X','utf8',path.join(__dirname,'manual_run.py')],{stdio:['pipe','pipe','inherit']});
    const done = new Promise((resolve,reject)=>{child.on('error',reject);child.on('close',resolve);});
    for await (const line of readline.createInterface({input:child.stdout})) {
      const {page,path:route,body} = JSON.parse(line);
      const origin = new URL(sources[page]).origin;
      const target = new URL(route,origin);
      let reply;
      try {
        if(target.origin!==origin || !target.pathname.startsWith('/api/')) throw Error('Unexpected request destination');
        const res = await browser.request.fetch(target.href,{method:body===null?'GET':'POST',data:body??undefined,maxRedirects:0,timeout:60000});
        try {
          if(!res.ok()) throw Error('HTTP '+res.status());
          reply={data:await res.json()};
        } finally { await res.dispose(); }
      } catch(e) {reply={error:route+' '+e.message.split('\n')[0]};}
      child.stdin.write(JSON.stringify(reply)+'\n');
    }
    process.exitCode = (await done) ?? 1;
  } finally {await browser.close();}
}
run().catch(e=>{console.error(e.message);process.exitCode=1;});
