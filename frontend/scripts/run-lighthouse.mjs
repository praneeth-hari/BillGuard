import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";

const FIXTURE_BILL = {
  bill_id: 1,
  status: "done",
  shop_name: "SAMPLE - Banyan Health Store (Demo)",
  bill_date: "2026-11-05",
  checked_at: "2026-12-01T10:00:05Z",
  ocr_confidence: 0.94,
  total_billed: "155.00",
  total_possible_overcharge: "15.00",
  couldnt_verify_count: 0,
  created_at: "2026-12-01T10:00:00Z",
  expires_at: "2026-12-02T10:00:00Z",
  line_items: [
    {
      id: 1,
      line_no: 1,
      raw_text: "Dolo 650mg 1 45.00 45.00",
      name: "Dolo 650mg",
      qty: "1.000",
      unit_price: "45.00",
      amount: "45.00",
      mrp: "30.00",
      batch: "B123",
      item_date: null,
      confidence: 0.96,
      drug_id: 101,
      match_score: 0.99,
    },
    {
      id: 2,
      line_no: 2,
      raw_text: "Azithral 500 1 110.00 110.00",
      name: "Azithral 500",
      qty: "1.000",
      unit_price: "110.00",
      amount: "110.00",
      mrp: "120.00",
      batch: "B456",
      item_date: null,
      confidence: 0.96,
      drug_id: 102,
      match_score: 0.98,
    },
  ],
  flags: [
    {
      id: 10,
      line_item_id: 1,
      check: "above_mrp",
      severity: "overcharge",
      amount: "15.00",
      evidence: {
        values_compared: { unit_price: "45.00", mrp: "30.00", qty: "1" },
      },
      confidence: 0.98,
      message: "Unit price exceeds MRP.",
      display: {
        title: "Charged above MRP",
        summary: "Unit price ₹45.00 is higher than MRP ₹30.00.",
        reference: "MRP printed on bill",
        calculation: "(₹45.00 − ₹30.00) × 1 = ₹15.00",
        amount_text: "₹15.00",
        stale: false,
      },
    },
  ],
};

const outDir = path.resolve("lighthouse");
fs.mkdirSync(outDir, { recursive: true });

const mockApi = http.createServer((req, res) => {
  res.setHeader("Content-Type", "application/json");
  if (req.url?.startsWith("/bills/1")) {
    res.end(JSON.stringify(FIXTURE_BILL));
    return;
  }
  if (req.url === "/health") {
    res.end(JSON.stringify({ status: "ok" }));
    return;
  }
  res.statusCode = 404;
  res.end(JSON.stringify({ detail: "Not found" }));
});

await new Promise((resolve) => mockApi.listen(8000, "127.0.0.1", resolve));

const preview = spawn("npx", ["vite", "preview", "--host", "127.0.0.1", "--port", "4173", "--strictPort"], {
  shell: true,
  stdio: "ignore",
});

async function waitForServer(url) {
  for (let i = 0; i < 40; i++) {
    try {
      const r = await fetch(url);
      if (r.ok) return;
    } catch {
      // retry
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

function runLighthouse(url, outFile) {
  return new Promise((resolve, reject) => {
    const proc = spawn(
      "npx",
      [
        "--yes",
        "lighthouse",
        url,
        "--output=json",
        `--output-path=${outFile}`,
        "--only-categories=performance,accessibility,best-practices,seo",
        '--chrome-flags="--headless=new --no-sandbox"',
        "--quiet",
      ],
      { shell: true, stdio: "inherit" },
    );
    proc.on("exit", (code) => {
      if (code === 0) resolve();
      else reject(new Error(`Lighthouse exited with code ${code}`));
    });
  });
}

function printScores(label, jsonPath) {
  const report = JSON.parse(fs.readFileSync(jsonPath, "utf-8"));
  const cats = report.categories;
  const scores = {
    performance: Math.round((cats.performance?.score ?? 0) * 100),
    accessibility: Math.round((cats.accessibility?.score ?? 0) * 100),
    bestPractices: Math.round((cats["best-practices"]?.score ?? 0) * 100),
    seo: Math.round((cats.seo?.score ?? 0) * 100),
  };
  console.log(`${label}:`, JSON.stringify(scores));
  for (const [key, cat] of Object.entries(cats)) {
    if ((cat.score ?? 1) < 1) {
      const failing = cat.auditRefs
        .map((r) => report.audits[r.id])
        .filter((a) => a && a.score !== null && a.score < 0.9)
        .map((a) => `${a.id} (${a.score})`);
      if (failing.length > 0) {
        console.log(`  [${key}] audits < 0.9:`, failing.join(", "));
      }
    }
  }
  return scores;
}

try {
  await waitForServer("http://127.0.0.1:4173/");
  const uploadJson = path.join(outDir, "upload.json");
  const reportJson = path.join(outDir, "report.json");
  await runLighthouse("http://127.0.0.1:4173/", uploadJson);
  await runLighthouse("http://127.0.0.1:4173/bills/1", reportJson);
  printScores("Upload", uploadJson);
  printScores("Report", reportJson);
} finally {
  preview.kill();
  mockApi.close();
}
