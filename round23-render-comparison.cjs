const {chromium}=require(String.raw`C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1105-1297-0_26.1105.1297.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules\playwright`);
const path=require('path');
const {pathToFileURL}=require('url');
(async()=>{
 const browser=await chromium.launch({executablePath:String.raw`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`,headless:true});
 const page=await browser.newPage({viewport:{width:1360,height:960},deviceScaleFactor:1});
 await page.goto(pathToFileURL(path.join(__dirname,'round23/upstream/comparison.html')).href);
 await page.screenshot({path:path.join(__dirname,'round23/upstream/comparison-preview.png'),fullPage:false});
 const broken=await page.locator('img').evaluateAll(images=>images.filter(im=>!im.complete||im.naturalWidth===0).map(im=>im.src));
 if(broken.length)throw new Error(JSON.stringify(broken));
 console.log(JSON.stringify({title:await page.title(),images:await page.locator('img').count(),brokenImages:broken.length}));
 await browser.close();
})().catch(error=>{console.error(error);process.exit(1)});
