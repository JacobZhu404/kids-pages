const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const [site, images, demo, frames] = process.argv.slice(2);
const file = (...parts) => pathToFileURL(path.join(...parts)).href;

(async () => {
  const browser = await chromium.launch({ channel: "chrome" });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, offline: true });
    page.setDefaultTimeout(7000);
    const shot = async name => {
      await page.evaluate(() => document.fonts.ready);
      await page.screenshot({ path: path.join(images, name + ".jpg"), quality: 88, animations: "disabled" });
    };
    if (site !== "-") {
      await page.goto(file(site, "index.html"));
      await shot("home");
      await page.locator("#home-directory-toggle").click();
      await shot("directory");
      await page.goto(file(site, "mistake-notebook", "index.html"));
      await page.getByText("共 14 道", { exact: true }).waitFor();
      await page.locator(".charts").scrollIntoViewIfNeeded();
      await shot("charts");
      await page.locator("#addBtn").click();
      await shot("editor");
      await page.locator("#imageLaunch").click();
      await shot("camera");
      await page.keyboard.press("Escape");
      const sample = await browser.newPage({ viewport: { width: 720, height: 420 } });
      await sample.setContent(`<body style="background:#fffaf0;padding:44px;font:32px system-ui;line-height:1.8;color:#273f57">
        <b>分数加法练习</b><div>计算：1/2 + 1/3</div><div>原作答：2/5</div><div style="color:#ad3423">订正：5/6</div>
      </body>`);
      const image = await sample.screenshot();
      await sample.close();
      await page.locator("#fileInput").setInputFiles({ name: "自编分数题.png", mimeType: "image/png", buffer: image });
      await page.locator("#imageCount").getByText("1 / 1 张").waitFor();
      await shot("photo");
      await page.locator("#doneImageEditor").click();
      await page.locator("#editor").evaluate(editor => editor.close());
      await page.getByText("异分母分数相加", { exact: true }).filter({ visible: true }).first().click();
      await shot("detail");
      await page.goto(file(site, "dfs-bfs", "index.html"));
      await page.getByRole("button", { name: "BFS 广度优先", exact: true }).scrollIntoViewIfNeeded();
      await shot("algorithm");
      await page.goto(file(site, "digital-practice.html"));
      await shot("practice");
    }
    if (frames) {
      await page.goto(file(demo) + "?video");
      const count = await page.evaluate(() => window.demoCount);
      fs.writeFileSync(path.join(frames, "narration.json"), JSON.stringify(await page.evaluate(() => window.demoNarration)));
      for (let i = 0; i < count; i++) {
        await page.evaluate(i => window.showDemo(i), i);
        await page.evaluate(async () => {
          await document.fonts.ready;
          await Promise.all([...document.images].map(img => img.decode()));
        });
        await page.waitForTimeout(650);
        await page.screenshot({ path: path.join(frames, String(i).padStart(2, "0") + ".png") });
      }
    }
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
