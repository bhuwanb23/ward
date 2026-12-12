# Ward visual assets

Fifteen original designs, each authored as an editable SVG and rasterized to a 2× PNG with headless Chrome. Every visual is generated from the locked architecture and real implementation data (15 nodes, 20 relationships, 410→200, three check states) — nothing is decorative stock art.

## Brand

| Asset | Use |
|---|---|
| `brand/ward-logo-primary.svg` / `.png` | Full logo with wordmark — README header |
| `brand/ward-logo-icon.svg` / `.png` | Square mark — favicon, social, slides |
| `brand/hero-banner.svg` / `.png` | README hero — pitch, stat cards, supersession chain |
| `brand/og-card.svg` / `.png` | Open Graph / link-preview card |

## Diagrams

| Asset | Shows |
|---|---|
| `diagrams/system-architecture.svg` / `.png` | CLI → core logic → single-file Relate store; no database server |
| `diagrams/graph-schema.svg` / `.png` | Six labels, eight relationship types, exact Cypher direction, PROV-DM projection |
| `diagrams/supersession-chain.svg` / `.png` | Nov 1 decision → Dec 2 supersession and stale call, and the guarded outcome |
| `diagrams/check-flow.svg` / `.png` | `ward check`: existence check → named-path traversal → STALE / CURRENT / NOT_FOUND |
| `diagrams/trace-flow.svg` / `.png` | `ward trace`: backward derivation path to agent and evidence, plus the unverifiable case |
| `diagrams/prov-dm-mapping.svg` / `.png` | Ward concepts mapped to W3C PROV-DM classes and relations |
| `diagrams/demo-contrast.svg` / `.png` | 410 without Ward vs 200 with Ward — the central argument |
| `diagrams/tech-stack.svg` / `.png` | Locked stack, core deps vs conditional stretch |
| `diagrams/rubric-impact.svg` / `.png` | Official judging weights and the 55-point graph/reproducibility core |
| `diagrams/impact-metrics.svg` / `.png` | 15 nodes, 20 edges, 3 states, 410→200, 90s demo, reproducible clone path |
| `diagrams/temporal-trace.svg` / `.png` | `--at` verdicts: justified at one date, stale at another |

## Regenerating a PNG

PNGs are rendered at 2× device scale from the SVGs. With Chrome installed:

```powershell
& 'C:\Program Files\Google\Chrome\Application\chrome.exe' `
  --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 `
  --user-data-dir="$env:TEMP\chrome-assets" `
  --window-size=1600,900 `
  --screenshot="assets\diagrams\demo-contrast.png" `
  "file:///D:/projects/database/ward/assets/diagrams/demo-contrast.svg"
```

Match `--window-size` to the SVG's `width`/`height` attributes (diagrams: 1600×900; hero: 1600×900; OG card: 1200×630; logo primary: 900×260; icon: 256×256).

Design system: deep navy `#070B14` / `#0B1224`, panel `#101827`, cyan `#22D3EE`, blue `#3B82F6`, green `#34D399`, amber `#FBBF24`, red `#F87171`, slate text. Source SVGs are the editable masters — edit them, then re-render the PNG.
