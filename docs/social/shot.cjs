const { chromium } = require("@playwright/test");
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1200, height: 627 } });
  await p.goto("file:///D:/BillGuard/docs/social/post1.html");
  await p.screenshot({ path: "D:/BillGuard/docs/social/post1-six-checks.png" });
  await b.close();
})();
