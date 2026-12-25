---
name: playwright-cli
description: Automate browser interactions, test web pages and work with Playwright tests using playwright-cli.
always_on: false
trigger:
  - playwright
  - playwright-cli
  - browser automation
  - e2e test
  - end-to-end test
  - web testing
  - browser test
  - playwright test
---

# Browser Automation with playwright-cli

## Quick start

```bash
playwright-cli open                    # open new browser
playwright-cli goto https://playwright.dev
playwright-cli click e15               # interact using refs from snapshot
playwright-cli type "page.click"
playwright-cli press Enter
playwright-cli screenshot              # take screenshot
playwright-cli close                   # close browser
```

## Core Commands

- `open [url]` - Open browser, optionally navigate
- `goto <url>` - Navigate to URL
- `click <ref>` - Click element by ref
- `fill <ref> <text> [--submit]` - Fill input, optionally submit
- `type <text>` - Type text at focused element
- `press <key>` - Press key (Enter, ArrowDown, etc.)
- `hover <ref>` - Hover element
- `select <ref> <value>` - Select option
- `check/uncheck <ref>` - Check/uncheck checkbox
- `snapshot` - Capture accessibility snapshot
- `find <text> [--regex] [--filename]` - Search snapshot
- `eval <js> [ref]` - Evaluate JS, optionally on element
- `dialog-accept/dismiss [text]` - Handle dialogs
- `resize <w> <h>` - Resize viewport
- `close` - Close current tab/browser

## Navigation & Tabs

```bash
playwright-cli go-back / go-forward / reload
playwright-cli tab-list / tab-new [url] / tab-close [n] / tab-select <n>
```

## Storage

```bash
playwright-cli state-save [file] / state-load <file>
playwright-cli cookie-list/get/set/delete/clear [--domain]
playwright-cli localstorage-list/get/set/delete/clear
playwright-cli sessionstorage-list/get/set/delete/clear
```

## Network & Mocking

```bash
playwright-cli route "<pattern>" abort
playwright-cli route "<pattern>" fulfill --json='{}' [--status=200] [--file=mock.json]
playwright-cli unroute "<pattern>"
playwright-cli requests [--failed] [--since=N]
playwright-cli wait-for-request/response "<pattern>"
playwright-cli mock-api <openapi-spec.yaml> [--base-url=...]
```

## Tracing & Video

```bash
playwright-cli tracing-start [--screenshots --snapshots]
playwright-cli tracing-stop [--filename=trace.zip]
playwright-cli video-start [--dir=videos]
playwright-cli video-stop [--filename=demo.webm]
```

## Sessions

```bash
playwright-cli -s=mysession open example.com --persistent
playwright-cli -s=mysession click e6
playwright-cli -s=mysession close
playwright-cli list / close-all / kill-all
```

## Code Generation

```bash
playwright-cli codegen https://example.com [--target=python|playwright-test]
```

## Installation

```bash
npm install -g @playwright/cli@latest
npx --no-install playwright --version
npx playwright cli <command>
```

---

**Note**: This skill documents `playwright-cli`. Install separately via `npm install -g @playwright/cli@latest` or use `npx playwright cli`. For Python Playwright, use `pytest-playwright` with the standard Python API.