<div align="center">
  <img src="./assets/icon.png" alt="Metric Contract Studio Logo" width="120" height="120" />

  <h1>Metric Contract Studio</h1>

  <p><strong>Crie, valide, pontue e exporte contratos de métricas de negócio para governança de analytics.</strong></p>
  <p><strong>Create, validate, score and export business metric contracts for analytics engineering governance.</strong></p>

  <p>
    <a href="#pt-br">PT-BR</a> ·
    <a href="#english">English</a> ·
    <a href="#live-demo">Live Demo</a> ·
    <a href="#stack">Stack</a> ·
    <a href="#architecture">Architecture</a> ·
    <a href="#quick-start">Quick Start</a> ·
    <a href="#author">Author</a>
  </p>

  <p>
    <img alt="Next.js" src="https://img.shields.io/badge/Next.js-16-000000?style=for-the-badge&logo=nextdotjs" />
    <img alt="TypeScript" src="https://img.shields.io/badge/TypeScript-Strict-3178C6?style=for-the-badge&logo=typescript&logoColor=white" />
    <img alt="Vitest" src="https://img.shields.io/badge/Vitest-Tests-729B1B?style=for-the-badge&logo=vitest&logoColor=white" />
    <img alt="Zod" src="https://img.shields.io/badge/Zod-Validation-3E67B1?style=for-the-badge" />
    <img alt="CI" src="https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=for-the-badge&logo=githubactions&logoColor=white" />
    <img alt="Status" src="https://img.shields.io/badge/Status-Lab%20demo-22C55E?style=for-the-badge" />
    <img alt="License" src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" />
  </p>
</div>

<p align="center">
  <img src="./assets/hero-cover.png" alt="Metric Contract Studio overview" width="100%" />
</p>

> **Lab / demo notice:** frontend-first portfolio app with **localStorage** persistence. Not a multi-user metric catalog, not a warehouse executor, and not a dbt/MetricFlow replacement.

---

## PT-BR

### Visão geral
O **Metric Contract Studio** trata métricas como contratos: pergunta de negócio, fórmula, grain, owner, validações, limitações, score de maturidade explicável, template SQL e export Markdown/dbt YAML.

### Problema
Times discutem receita, conversão e churn porque cada dashboard carrega uma definição diferente — e ninguém tem um artefato compartilhado de governança.

### Para quem
Analytics engineers, data analysts e product analysts que precisam padronizar KPIs antes do deck executivo.

### Funcionalidades
- Biblioteca de métricas e editor de contrato por seções
- Validação com Zod como fronteira de persistência (soft-parse no load) + regras de completude
- Gates de `ready`: bloqueia status pronto quando faltam owner/fórmula/fonte/grain/regras (e numerador/denominator em taxas)
- Score de maturidade 0–100 explicável (pontos ganhos/perdidos)
- Fluxo local de revisão: submeter → aprovar/rejeitar (simulado no browser, não multi-usuário)
- Histórico de versões + diff de campos de governança
- Geração de template SQL + export Markdown e YAML estilo dbt/MetricFlow (**documentação**, não execução)
- Caso de conflito: "taxa de conversão" do Marketing vs Product resolvida em um contrato (`/cases/conversion-conflict`)
- Alertas críticos (ex.: taxa sem denominador)
- 5 métricas demo SaaS/e-commerce no primeiro acesso
- 20 testes Vitest da lógica de domínio + CI (lint/typecheck/test/build)

### Escopo e limites (honestos)
- Sem backend, auth ou colaboração multi-usuário (revisão é simulada localmente)
- SQL é documentação/template — **não executa** no warehouse
- Sem integração dbt / MetricFlow / semantic layer (export é apenas template)
- Persistência apenas em `localStorage`

---

## English

### Overview
**Metric Contract Studio** treats metrics as contracts: business question, formula, grain, owner, validations, limitations, explainable maturity score, SQL template and Markdown/dbt YAML export.

### Problem
Teams argue about revenue, conversion and churn because every dashboard encodes a different definition — with no shared governance artifact.

### Who it is for
Analytics engineers, data analysts and product analysts who need KPI contracts before the board deck.

### Features
- Metrics library and sectioned contract editor
- Zod as persistence boundary (soft-parse on load) + completeness rules
- Ready gates: blocks `ready` status when owner/formula/source/grain/rules (and ratio numerator/denominator) are missing
- Explainable 0–100 maturity score (earned vs lost points)
- Local review workflow: submit → approve/reject (browser-simulated, not multi-user)
- Version history + governance-field diff
- SQL template generation + Markdown export and dbt/MetricFlow-style YAML (**documentation**, not execution)
- Conflict case: Marketing vs Product "conversion rate" resolved into one contract (`/cases/conversion-conflict`)
- Critical alerts (e.g. rate without denominator)
- Five SaaS/e-commerce demo metrics on first visit
- 20 Vitest domain tests + CI (lint/typecheck/test/build)

### Scope and honest limits
- No backend, auth or multi-user collaboration (review is locally simulated)
- SQL is documentation/template — **does not execute** in a warehouse
- No dbt / MetricFlow / semantic-layer sync (YAML export is a template only)
- Persistence is `localStorage` only

---

## Live Demo

| Surface | URL |
|---|---|
| **Public lab** | [https://metric-contract-studio.vercel.app](https://metric-contract-studio.vercel.app) |
| **GitHub** | [https://github.com/BarujaFe1/metric-contract-studio](https://github.com/BarujaFe1/metric-contract-studio) |

**How to try:** open the app → browse demo contracts → open maturity score → trigger a validation alert → resolve the conversion conflict case → submit for local review → check version diff → generate SQL template → export Markdown/dbt YAML.

---

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="./assets/screenshots/01-home-hero.png" alt="Home" /><br /><sub><strong>Home</strong></sub></td>
    <td width="50%"><img src="./assets/screenshots/02-metrics-library.png" alt="Library" /><br /><sub><strong>Metrics library</strong></sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="./assets/screenshots/03-metric-detail.png" alt="Detail" /><br /><sub><strong>Metric detail</strong></sub></td>
    <td width="50%"><img src="./assets/screenshots/04-metric-editor.png" alt="Editor" /><br /><sub><strong>Editor</strong></sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="./assets/screenshots/05-sql-and-export.png" alt="SQL export" /><br /><sub><strong>SQL + export</strong></sub></td>
    <td width="50%"><img src="./assets/screenshots/06-methodology.png" alt="Methodology" /><br /><sub><strong>Methodology</strong></sub></td>
  </tr>
</table>

---

## Stack

| Layer | Technology |
|---|---|
| App | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4 |
| State / validation | Zustand, Zod (persistence boundary), localStorage |
| Charts / tests / CI | Recharts, Vitest, ESLint, GitHub Actions |
| Deploy | Vercel |

---

## Architecture

```txt
src/
  app/            Next.js App Router pages (+ /cases/conversion-conflict)
  components/     UI (forms, metrics, layout, export, approval, versions)
  lib/            metric-model, validation, maturity-score, contract-diff,
                  contract-versions, sql-generator, markdown-export,
                  dbt-export, conflict-case, schemas, storage, store
  tests/          Vitest domain tests
docs/             architecture, testing, deployment, methodology, handoff
assets/           icon, hero, screenshots
```

Flow: edit contract → validate → score maturity → SQL template / Markdown / dbt YAML export → persist in browser storage.

Details: [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)

---

## Quick Start

**Prerequisites:** Node.js 20+, npm, Git.

```bash
git clone https://github.com/BarujaFe1/metric-contract-studio.git
cd metric-contract-studio
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000). Demo metrics load automatically on first visit. No secrets required (see `.env.example`).

## Scripts

```bash
npm run dev         # development server
npm run lint        # ESLint
npm run typecheck   # tsc --noEmit
npm test            # Vitest
npm run build       # production build
npm run quality     # lint + typecheck + test + build
```

---

## Technical decisions

| Choice | Trade-off |
| --- | --- |
| Frontend-first, no backend | Instant deployable demo; no multi-user sync yet |
| Pure `lib/` domain | Easy tests; UI stays thin |
| Explainable maturity score | Governance becomes measurable, not subjective |
| SQL/YAML as artifacts (not execution) | Warehouse risk stays out of the MVP |

More: [`docs/TECHNICAL_DECISIONS.md`](./docs/TECHNICAL_DECISIONS.md)

---

## Roadmap

- ~~Review workflow and contract versioning~~ → delivered as local simulation
- Shared persistence (API + database) and real multi-user review
- Wired semantic-layer sync and connected quality checks
- Optional Playwright E2E path

---

## Documentation map

- [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)
- [`docs/TECHNICAL_DECISIONS.md`](./docs/TECHNICAL_DECISIONS.md)
- [`docs/TESTING.md`](./docs/TESTING.md)
- [`docs/DEPLOYMENT.md`](./docs/DEPLOYMENT.md)
- [`docs/metric-contract-methodology.md`](./docs/metric-contract-methodology.md)
- [`docs/portfolio-case.md`](./docs/portfolio-case.md)
- [`docs/AUDIT_REPORT.md`](./docs/AUDIT_REPORT.md)

---

## Author

**Felipe Alirio Baruja** — data / product / full-stack portfolio.

- Portfolio: [https://barujafe.vercel.app/](https://barujafe.vercel.app/)
- GitHub: [https://github.com/BarujaFe1](https://github.com/BarujaFe1)
- LinkedIn: [https://www.linkedin.com/in/barujafe/](https://www.linkedin.com/in/barujafe/)

---

## License

MIT — see [`LICENSE`](./LICENSE).
