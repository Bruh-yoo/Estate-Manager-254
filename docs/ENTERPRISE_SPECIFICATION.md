# Enterprise System Design Specification

## SilverBirch AI Estate Management Platform ("Estate-Manager")

This **Enterprise System Design Specification** outlines the complete architecture, data model, modules, and implementation plan for the **SilverBirch AI Estate Management Platform** ("Estate-Manager"). The solution replaces the current Excel-based workflow with a modern web/mobile app with full AI-powered auditing. It includes secure member/plot management, contributions and payments (M-PESA and QuickBooks integrations), expenses, CCTV/security operations, and comprehensive reporting. All business rules from the uploaded Excel (member contributions, service charges, penalties, carry-forward, balances, etc.) are migrated as backend logic. The system is designed for a Kenyan gated community, complying with Kenyan Data Protection and security regulations.

### Key highlights:

- **Modular Architecture:** A cloud-based **monorepo** structure with Next.js frontend, FastAPI backend, PostgreSQL DB, Redis cache, and AI microservices. This monorepo approach (one repo housing frontend, mobile, backend, etc.) simplifies versioning and deployment. The design is microservices-oriented with separate components for uploads, calculations, AI, and CCTV operations.

- **Data Model:** An extensible relational schema captures all workbook data. Core entities include **Members, Plots, Owners, Tenants, Contributions, Service Charges, Payments, Expenses, AuditLogs, Roles, CCTV Cameras, VisitorRecords,** etc. Relationships are normalized and designed for query performance. All original Excel formulas are stored and re-implemented in code; formula derivations are logged for audit.

- **API Design:** A full **OpenAPI 3.0** specification defines REST endpoints (e.g. `GET /members/{id}/contributions`, `POST /uploads/excel`) with standardized request/response schemas. Authentication (JWT/OAuth2), RBAC, and file upload endpoints are included.

- **UI/UX:** A polished Next.js/Tailwind frontend (plus PWA mobile app) provides dashboards for **Admins, Finance, Committee Members,** and **Residents**. The color palette uses **forest green** and **silver/white** tokens (matching the uploaded SilverBirch logo and image) for branding. The UI includes charts, tables, and smooth animations (hover effects, counters, skeleton loaders) for a high-quality experience.

- **AI & Analytics:** AI modules perform data-quality checks, formula audits, reconciliation, risk predictions (defaulters, cashflow), and generate executive insights. A **Natural Language Assistant** (RAG-enabled) allows querying the data (e.g. "Show outstanding balances" or "Why did total change in June?").

- **Excel & QuickBooks Ingestion:** The system supports **Excel (.xlsx)** and **QuickBooks Online** imports. The Excel import engine reads every sheet, cell, formula and preserves the original formula text. A Formula Translation Engine converts Excel logic into backend functions, storing the original formulas for traceability. QuickBooks integration uses Intuit's RESTful API (OAuth2) to sync customers, invoices, payments, and chart-of-accounts.

- **Security & Compliance:** Implements Kenyan **Data Protection Act (2019)** requirements: data minimization, encryption (at rest/in transit), breach recovery, and audit logging. Role-Based Access Control (RBAC) ensures only authorized Board members (Chairman, Secretary, Treasurer, etc.) and staff can access sensitive modules (e.g. CCTV feeds). CCTV and surveillance comply with Kenya's draft CCTV policy: private estate cameras are viewable only by authorized roles, with logs of any sharing to law enforcement.

- **DevOps & Deployment:** The solution is containerized (Docker), with CI/CD (GitHub Actions) and Kubernetes-ready manifests. Infrastructure as code (IaC) and monitoring/logging ensure reliability.

- **Testing & QA:** Comprehensive test suite includes unit tests for calculations, integration tests for imports, end-to-end UI tests, and AI audit validation tests.

- **Costs & Phases:** We provide an implementation roadmap with sprint-wise deliverables, estimated effort, and costs. For a Kenyan market project of this scope, build cost is roughly **KES 11–19 million**, with monthly ops costs (cloud, AI APIs, comms) on the order of **KES 100k–450k** (depending on usage).

- **Deliverables:** The output will include a complete GitHub-ready monorepo with modular code (frontend, backend, mobile, ETL, AI, etc.), architecture diagrams, database schema/migrations, API specs, design tokens, documentation (developer & user), and more. We also provide *50+ AI-agent prompts*, each focused on a specific module or file, so an autonomous agent can generate the code module-by-module.

All aspects of the original Excel logic (formulas, discounts, caps, penalty rules, service-charge offsets, etc.) are preserved in the backend and verified by tests. We assume certain unspecified parameters (e.g. exact number of members, hosting provider choice) and flag them as assumptions. Where relevant, we reference official sources (Kenya DPA, Safaricom Daraja, QuickBooks docs) to ensure compliance and feasibility.

---

## Table of Contents

1. [System Architecture (Mermaid Diagram)](#system-architecture)
2. [Database Schema & ER Diagram](#database-schema)
3. [Key Business Entities & Relationships](#entities)
4. [Module Breakdown](#modules)
   - Member & Property Management
   - Contributions & Service Charges
   - Payments (M-PESA, Bank, QuickBooks)
   - Expenses & Accounting
   - Reporting & Documents
   - CCTV / Security Operations
   - Visitor & Gate Management
   - Maintenance & Tickets
   - Email & Communication (AI Agent)
   - Analytics & Dashboards
   - Settings & Administration
5. [UI Design & Tokens](#ui-design)
6. [API Specification (OpenAPI Samples)](#api-spec)
7. [AI Modules](#ai-modules)
8. [Integration Engines](#ingestion-engines)
   - Excel Import & Formula Engine
   - QuickBooks Integration
9. [Security & Governance](#security)
10. [DevOps & Deployment](#devops)
11. [Testing Strategy](#testing)
12. [Cost Estimate Tables](#costs)
13. [Implementation Roadmap & Phases](#roadmap)
14. [GitHub Repository Structure](#repo-structure)
15. [AI Agent Prompt Library](#ai-prompts)
16. [Assumptions](#assumptions)
17. [References](#references)
18. [Deliverables & Checklist](#deliverables)

---

## System Architecture <a name="system-architecture"></a>

The platform uses a **cloud-native microservices architecture**. Below is a high-level diagram of the core components and interactions:

```mermaid
flowchart LR
    subgraph User Interface
        A[Web App (Next.js, React)]
        B[Mobile App (React N.)  ]
    end
    subgraph API & BFF
        G[API Gateway (Auth, Rate-Limit)]
        F[Backend-For-Frontend (GraphQL/REST)]
    end
    subgraph Core Services
        SVC1[Member & Plot Service]
        SVC2[Contributions Service]
        SVC3[Payments Service]
        SVC4[Expenses Service]
        SVC5[CCTV/Security Service]
        SVC6[Visitor/Gate Service]
        SVC7[Reports Service]
        SVC8[Notification Service]
        AI_SVC[AI/Audit Services]
        ETL_SVC[Excel/QuickBooks Import Service]
    end
    subgraph Data Stores
        DB[(PostgreSQL Cluster)]
        REDIS[(Redis Cache)]
        BUCKET[(Object Storage (Excel, Docs, CCTV) )]
    end
    subgraph External
        DarajaAPI[M-PESA Daraja API]
        QBAPI[QuickBooks API]
        CCTVFeeds[CCTV Streams / NVR]
    end

    A -->|HTTPS| G
    B -->|HTTPS| G
    G --> F
    F --> SVC1 & SVC2 & SVC3 & SVC4 & SVC5 & SVC6 & SVC7 & SVC8
    SVC1 & SVC2 & SVC3 & SVC4 & SVC5 & SVC6 & SVC7 & SVC8 --> DB
    SVC1 & SVC2 & SVC3 & SVC4 & SVC5 & SVC6 & SVC7 & SVC8 --> REDIS
    SVC1 & SVC2 & SVC3 & SVC4 & SVC5 & SVC6 & SVC7 & SVC8 --> BUCKET
    ETL_SVC --> DB
    ETL_SVC --> BUCKET
    AI_SVC --> DB
    AI_SVC --> SVC7
    SVC3 --> DarajaAPI
    ETL_SVC --> QBAPI
    SVC5 --> CCTVFeeds
```

This diagram shows: 
- **Frontends (A/B)** connect via an **API Gateway** and BFF to domain services. 
- Each service is stateless and exposes its own REST/GraphQL API, orchestrated by the BFF.
- **Databases/Cache:** PostgreSQL holds relational data; Redis caches frequent lookups. Object storage holds original Excel/QuickBooks files, reports (PDF/Excel), and CCTV video snippets.
- **External integrations:** Daraja (M-PESA) and QuickBooks are consumed via their REST APIs (OAuth2).
- **AI Processing:** AI services operate on stored data (queries DB, stores findings, alerts).

This multi-layered architecture (UI → API Gateway → BFF → Microservices → Data) follows enterprise best practices. The **API Gateway** handles authentication (JWT/OAuth2) and rate-limiting. A **BFF layer** (Backend-for-Frontend) provides optimized endpoints for the UI, aggregating data from multiple microservices as needed. Domain microservices (e.g. Contributions, Payments) are independently deployable and communicate via REST and events. We use an event bus (Kafka or Redis Streams) for asynchronous tasks (e.g. update aggregates, trigger AI analysis, send notifications).

---

## Database Schema & ER Diagram <a name="database-schema"></a>

The **PostgreSQL schema** captures all business entities. Key tables include:

- **Users/Roles:** `users`, `roles`, `user_roles` (system accounts: Admin, Finance, Committee (Board), Security, Member). 
- **Members & Plots:** `members` (owner/tenant profiles), `plots`, and a join table `plot_owners` (to allow multiple owners per plot). `tenants` link to plots.
- **Contributions:** `contribution_plans` (first, second, monthly, discount rules), `contributions` (scheduled charges per member/plot), `contribution_payments` (records of payments against contributions).
- **Service Charges:** `service_charge_plans`, `service_charges` (monthly/variable charges), `service_payments`.
- **Expenses/Income:** `expenses`, `incomes`, `recurring_expenses`, `expense_categories`.
- **Payments:** `payments` (generic payments by members, linked to contributions/service charges), `mpesa_transactions` (MPesa STK pushes/notifications), `bank_transactions`.
- **Receipts & Statements:** `statements`, `receipts` (generated docs).
- **Audit & Notifications:** `audit_logs`, `notifications` (in-app/email alerts), `email_logs`.
- **AI Findings:** `ai_findings`, `ai_models`, `ai_features`.
- **Security/SOC:** `cameras`, `camera_views`, `security_incidents`, `visitor_logs`, `gate_entries`.
- **Integration:** `excel_imports`, `excel_sheets`, `excel_cells` (storing raw Excel content and formulas), `quickbooks_imports`.

Below is an **Entity-Relationship diagram** (ERD) highlighting core relationships:

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    ROLES ||--o{ USER_ROLES : grants
    USERS ||--o{ NOTIFICATIONS : receives
    PLOTS ||--o{ PLOT_OWNERS : contains
    MEMBERS ||--o{ PLOT_OWNERS : owns
    PLOTS ||--o{ TENANTS : has
    MEMBERS ||--o{ TENANTS : occupies
    PLOTS ||--o{ CONTRIBUTIONS : incurrs
    MEMBERS ||--o{ CONTRIBUTIONS : pays
    CONTRIBUTIONS ||--o{ PAYMENTS : includes
    PAYMENTS ||--|| PAYMENT_TYPES : of
    EXPENSES ||--|| EXPENSE_CATEGORIES : categorized_by
    PLOTS ||--o{ SERVICE_CHARGES : billed
    MEMBERS ||--o{ SERVICE_CHARGES : obligated_for
    SECURITY_INCIDENTS ||--|| CAMERAS : involved_in
    VISITOR_LOGS ||--|| GATE_ENTRIES : logged_at
    GATE_ENTRIES ||--|| MEMBERS : by
```

- **Legend:**  
  - `||` = one, `{` = many.  
  - A line with `||--o{` (one-to-many) indicates a foreign-key relationship.  
  - e.g. *PLOTS (1) –< (many) TENANTS* means each plot can have many tenants.

**Key relationships:** A **plot** can have multiple **owners** (`members`), and can be occupied by **tenants**. Each **contribution** or **service charge** is linked to a particular plot (or member), and multiple **payments** may be applied to it. The AI audits and analytics will rely on joining these tables (e.g. to compute arrears per member). Security tables link **cameras** to **incidents**, and **visitor logs** to **gate entries** for full tracking.

**Sample SQL Schema Snippets:** (abbreviated)

```sql
-- Members and plots
CREATE TABLE members (
    id SERIAL PRIMARY KEY,
    first_name TEXT, last_name TEXT,
    email TEXT, phone TEXT,
    is_active BOOLEAN DEFAULT TRUE
);
CREATE TABLE plots (
    id SERIAL PRIMARY KEY,
    plot_number TEXT UNIQUE,
    block TEXT,
    area_sq_m NUMERIC
);
CREATE TABLE plot_owners (
    plot_id INT REFERENCES plots(id),
    member_id INT REFERENCES members(id),
    is_primary_owner BOOL DEFAULT FALSE,
    PRIMARY KEY(plot_id, member_id)
);
CREATE TABLE tenants (
    id SERIAL PRIMARY KEY,
    member_id INT REFERENCES members(id),
    plot_id INT REFERENCES plots(id),
    move_in DATE,
    move_out DATE
);
-- Contributions and payments
CREATE TABLE contribution_plans (
    id SERIAL PRIMARY KEY,
    name TEXT,
    amount NUMERIC, -- base contribution
    contribution_type TEXT, -- e.g. 'first', 'second', 'monthly'
    discount_rate NUMERIC,
    penalty_rate NUMERIC,
    penalty_cap NUMERIC
);
CREATE TABLE contributions (
    id SERIAL PRIMARY KEY,
    plan_id INT REFERENCES contribution_plans(id),
    plot_id INT REFERENCES plots(id),
    due_date DATE,
    amount_due NUMERIC,
    amount_paid NUMERIC DEFAULT 0,
    status TEXT, -- 'due', 'paid', 'overdue'
    created_at TIMESTAMP, updated_at TIMESTAMP
);
CREATE TABLE payments (
    id SERIAL PRIMARY KEY,
    member_id INT REFERENCES members(id),
    contribution_id INT REFERENCES contributions(id),
    amount NUMERIC,
    payment_date DATE,
    method TEXT, -- 'MPESA','Bank','Cash'
    reference TEXT
);
-- CCTV and security logs
CREATE TABLE cameras (
    id SERIAL PRIMARY KEY,
    location TEXT,
    description TEXT,
    rtsp_url TEXT
);
CREATE TABLE security_incidents (
    id SERIAL PRIMARY KEY,
    camera_id INT REFERENCES cameras(id),
    timestamp TIMESTAMPTZ,
    description TEXT,
    image_url TEXT
);
CREATE TABLE visitor_logs (
    id SERIAL PRIMARY KEY,
    name TEXT,
    id_number TEXT,
    vehicle_no TEXT,
    check_in TIMESTAMPTZ,
    check_out TIMESTAMPTZ,
    purpose TEXT
);
CREATE TABLE gate_entries (
    id SERIAL PRIMARY KEY,
    member_id INT REFERENCES members(id),
    vehicle TEXT,
    timestamp TIMESTAMPTZ,
    is_inbound BOOLEAN
);
```

These tables (and many more for emails, AI, receipts, etc.) are defined with indexes and constraints for data integrity. Migration scripts will set these up in version control.

---

## Key Business Entities & Relationships <a name="entities"></a>

Based on the Excel workbook and estate requirements, the main **business entities** are:

- **Member**: An individual (owner, tenant, family) associated with a plot. Stores personal and contact details, KYC info, membership status.
- **Plot/Property**: A land unit with possibly multiple owners. Each plot has coordinates, size, and may have associated charges.
- **Contribution**: Scheduled fees (first/second contributions, monthly levies) assigned to a plot or member. Each has rules for discounts, penalties, and carry-forward as in the workbook.
- **Service Charge**: Monthly estate maintenance fee per plot (possibly scaled by plot size). Includes carry-forward and credit offset rules.
- **Payment**: Records of payments (MPESA, bank transfers, cash) made by members towards contributions or service charges. Includes status (pending, reconciled) and audit logs.
- **Penalty**: Interest or fixed penalties applied to overdue balances. Penalty rules (daily %, cap) are stored and applied automatically each period.
- **Expense/Income**: Estate financial transactions (vendors, salaries, recurring/subscriptions).
- **Receipt/Statement**: Document generated for each payment or monthly statement.
- **Camera**: A CCTV camera installed in the estate (location, stream info).
- **Security Incident**: An event captured by cameras or guards (timestamped).
- **Visitor**: Records of non-member visitors (names, IDs, vehicle details).
- **Gate Entry**: Logs of vehicles/members entering/exiting gates.
- **BoardMember**: A special user role drawn from members, assigned roles (Chairman, Secretary, Treasurer, etc.) with extra permissions.
- **User**: System login accounts (members, staff, board, admins) with roles.

**Relationships:**  
- Members ↔️ Plots: Many-to-many (a plot can have multiple owners, an owner can hold multiple plots). Implemented via `plot_owners`.
- Plot ↔️ ServiceCharge/Contribution: One-to-many (each month, charges issued per plot).
- Member ↔️ Payment: One-to-many (members make multiple payments).
- Camera ↔️ Incident: One-to-many (each camera logs many incidents).

By mapping every column from the Excel workbook (including hidden/formula cells) to fields in these tables, we ensure **100% of the original data** is captured. For example, if the sheet had "CarryForwardBalance" formulas, the DB has fields `carry_forward_balance` on the `contributions` table, computed in code (rather than formula) each billing cycle.

---

## Module Breakdown <a name="modules"></a>

We decompose the system into functional modules, each with its components and AI agents. For each module, we explain its purpose, components, and interactions.

### 1. Member & Property Management

**Functions:**

- **Member Profiles:** CRUD of owners/tenants; contact info, ID documents, membership start/end dates.  
- **Property (Plot) Registry:** CRUD of plots; assign location, size, category (residential, commercial).  
- **Ownership & Tenancy:** Link owners to plots, track co-owners; manage tenant assignments.  
- **Board Roles:** Define board positions (Chairman, Secretary, Treasurer, etc.) assigned to member profiles. These roles get additional privileges (e.g. viewing CCTV).  

**Components:**

- **Backend:** `MemberService`, `PlotService` with REST endpoints (`GET/POST /members`, `/plots`).  
- **Frontend:** Admin screens to add/edit members and plots. Member self-service profile page.  
- **Database:** Tables as above. Index on Member ID, Plot number.  

**Notes:** Kenyan data laws require minimal personal data (we store only what's needed). The system enforces data deletion when membership ends or when requested (right to erasure).

### 2. Contribution & Penalty Engine

**Functions:**

- **Contribution Plans:** Encode rules from the Excel (first contribution, second contribution, monthly contributions). E.g. first contribution might be 1.5x annual fee, second is another percentage, etc.
- **Billing:** Each billing cycle (monthly), generate contribution records per member/plot according to the plan. Also apply any discounts (e.g. early payment) and compute arrears.
- **Arrears & Penalties:** Automatically calculate penalties on overdue balances (daily or monthly interest). Apply caps as per rules. Update balances daily or monthly cutoff.
- **Carry-Forward Balances:** Maintain carry-forward of excess payments (credits) to next period, and offset service charges if applicable (per the workbook logic).
- **Invoicing:** Issue invoices/statements for contributions due; link to PDF generator.

**Components:**

- **Backend:** `ContributionService` with scheduled jobs (e.g. daily cron or on-demand) to recalc balances and penalties. Business logic modules implement the Excel formulas.
- **Database:** Tables for contribution plans, contributions, and logs of calculations. E.g., store original Excel formula for reference.
- **Frontend:** Finance dashboard to preview and post contributions; members see upcoming dues and past payments; statements page.
- **AI:** Formula Audit Agent checks if any formula deviates; Data Quality Agent flags missing contributions.

**Notes:** All Excel formulas (IF conditions, lookups, sum ranges) are implemented in code. For transparency, original formula text is stored in an `excel_formulas` table, and an AI audit report can explain each calculation chain.

### 3. Service Charge Module

**Functions:**

- **Monthly Service Charge:** Automatically generate the monthly service charge (maintenance fee) for each plot. This may depend on plot size or category.
- **Credits/Debits:** Apply any credits (pre-paid amounts) or debits (adjustments) as per policy.
- **Carry-Forward & Offsets:** If members overpay service charges, carry forward to next month; if underpay, add to arrears. Offsets may allow service charge credits to reduce next contributions.
- **Statements:** Combine contributions and service charges into one statement per member.

**Components:**

- **Backend:** `ServiceChargeService`. Job scheduled at month-end to create charges for the next month.
- **DB:** `service_charge_plans`, `service_charges` tables. Field for `carry_forward_balance`.
- **Frontend:** Finance screen showing service charge trends; member portal shows upcoming service charges.
- **AI:** Reconciliation Agent checks total expected service charges vs actual receipts each month.

### 4. Payments & M-PESA Integration

**Functions:**

- **Payment Recording:** Record payments from members for contributions/service charges. Support methods: MPESA, Bank (EFT/RTGS), Cash.
- **M-PESA STK Push:** Integrate with Safaricom's **Daraja API** for payment requests (STK Push) and payment notifications (C2B). This automates sending payment prompts and reconciling payments.
- **Bank Reconciliation:** Link bank transfers to expected payments. Optionally integrate with bank API or QuickBooks ledger.
- **Receipts:** Generate and email receipts for each successful payment. 
- **Failed Payments:** Track and retry failed STK pushes.

**Components:**

- **Backend:** `PaymentService`. Implements Daraja auth (OAuth) and APIs. A Celery queue triggers STK pushes. Confirms via callback endpoint.
- **Database:** `mpesa_transactions` table (transaction ID, status, amount). `payments` table references these.
- **Frontend:** Invoices page with "Pay Now (MPESA)" button. Admin view for pending CR (Credit Requests).
- **AI:** Payment Verification Agent (extracts details from emailed proofs and auto-matches to member accounts).

**Notes:** We cite Safaricom docs to highlight use of Daraja 3.0 APIs. M-PESA integration ensures seamless digital payments in Kenya.

### 5. Finance & Accounting Dashboard

**Functions:**

- **Income/Expenditure:** Track all cash flows: contribution and service charge receipts, and all expenses.
- **Recurring vs One-off Expenses:** Classify expenses (e.g. monthly staff salary vs occasional repairs).
- **Budget vs Actual:** Compare budgeted expenses to actuals.
- **Financial Statements:** Generate monthly Income Statement, Balance Sheet, Cashflow Statement for audit.
- **AR Ledger:** Show who owes what (aged receivables).
- **General Ledger (optional):** If integrating with QuickBooks, sync journals.

**Components:**

- **Backend:** `FinanceService` aggregates data. Reports engine generates charts/data.
- **Database:** `expenses`, `incomes`, `budgets`.
- **Frontend:** Finance dashboard: charts for monthly revenue vs expense, pie charts of expense categories, tables of unpaid balances.
- **AI:** Reconciliation Agent flags discrepancies (e.g. total bank deposits ≠ total recorded receipts).

### 6. Excel Import & Formula Translation Engine

**Functions:**

- **Upload Engine:** Accept `.xlsx/.xls` Excel files or pasted tabular data. Show a preview of imported sheets.
- **Parser:** Read every sheet, row, column, including hidden rows/columns and merged headers.
- **Formula Extraction:** For each cell with a formula, store the formula text and the computed value.
- **Normalization:** Map imported rows into normalized DB tables (e.g. map "Contributions" sheet rows into `contributions` records).
- **Versioning:** Keep history of each uploaded workbook; allow rollback or diff between versions.
- **Validation:** Run sanity checks (consistent totals, no duplicate entries, data types).
- **Audit Trail:** Record who uploaded and when, and the result of validations.

**Components:**

- **Backend:** `ImportService` using Python libraries (openpyxl/xlwings) or Node (exceljs) to read workbooks.
- **Database:** Tables: `workbooks` (metadata), `sheets`, `cells`, `formulas`. 
- **Frontend:** Admin UI for uploading and reviewing an import; highlight errors.
- **AI:** Data Quality Agent checks for missing columns or unexpected blanks.

**Note:** This is critical: **100% of workbook data** must be captured. Every formula's *logic* must be reproduced. We'll store each formula (as text) and use it to generate unit tests comparing the backend result to the Excel result.

### 7. Reporting & Documents

**Functions:**

- **Statements & Receipts:** Generate PDF/Excel for monthly statements (due amounts, payments) and receipts. Branded with estate logo.  
- **Contribution Reports:** Aggregate monthly collection, defaulters list, distribution by scheme.  
- **Service Charge Reports:** Similar reports for service charges.  
- **Financial Reports:** Export P&L, cashflow, budget comparisons.  
- **Audit Reports:** List AI findings, formula changes, reconciliation mismatches.

**Components:**

- **Backend:** Reporting templates engine (e.g. using Pandoc, wkhtmltopdf, or Next.js server-side PDF).
- **Frontend:** UI to filter reports (by date, member, etc.) and download PDFs/Excel.
- **Storage:** Store generated reports in Object Storage for compliance and email attachments.

**Notes:** Reports should match exactly the Excel logic for consistency. E.g., if an executive queries "Total arrears", it should equal the workbook's "Arrears" sheet sum.

### 8. Security & CCTV Operations Center

**Functions:**

- **CCTV Integration:** Connect to estate CCTV network (RTSP streams). Display live feeds in the admin portal for authorized roles.  
- **Incident Management:** Log security incidents (manual or AI-detected). Attach camera snapshots.  
- **Access Control:** Manage gate access (see below).  
- **Alerting:** AI can analyze camera feeds for anomalies (motion after hours) and send alerts.  
- **Privacy Compliance:** Per Kenya's draft CCTV policy, only Board members (with legitimate purpose) may view cameras. Access requests are logged.  

**Components:**

- **Backend:** `SecurityService` that connects to camera feeds (using a video processing library) and stores incident logs.  
- **Database:** `cameras` table with stream info, `incidents`.  
- **Frontend:** SOC Dashboard showing live camera grid, map, incident list. Controls for playback or snapshots.  
- **AI:** Video analytics (optional) for intrusion or fire detection.  
- **Encryption:** All video streams and snapshots are encrypted in transit (HTTPS, WebRTC) and at rest.

### 9. Visitor & Gate Management

**Functions:**

- **Gate Entry Logging:** Track member and visitor vehicles entering/exiting.  
- **Visitor Registration:** Check in visitors at gate: capture name, ID, vehicle, host (member). Issue a QR badge if needed.  
- **Access Control:** Optionally integrate with automatic gates (e.g. via IoT) for members.  
- **Alerts:** Notify host member when guest arrives.  
- **Reporting:** Daily visitor logs and gate pass reports for audit.

**Components:**

- **Backend:** `GateService` and `VisitorService`.  
- **Database:** `gate_entries`, `visitor_logs`.  
- **Frontend:** Gatehouse UI (mobile-friendly) for guards; Member portal shows upcoming visitors.
- **AI:** OCR on ID scans, anomaly detection (repeat offenders).

### 10. Maintenance & Complaints

**Functions:**

- **Maintenance Requests:** Residents submit repair requests (plumbing, landscaping, etc.) with priority. Track status and assign to contractors.  
- **Contractor Management:** Maintain a list of vendors/contractors, work orders, invoicing.  
- **Complaints:** Categorize complaints (security, noise, utilities). Track resolutions and SLA.  
- **Work Orders:** Generate jobs for approved maintenance tasks. Notify assigned staff.

**Components:**

- **Backend:** `MaintenanceService`, `ComplaintService`.  
- **Database:** `maintenance_requests`, `contractors`, `complaints`.  
- **Frontend:** Resident portal request form; Admin panel to assign/close tasks.  
- **AI:** Complaints triage (classify urgency), maintenance scheduling predictions.

### 11. Email & Communication AI Agent

**Functions:**

- **Email Automation:** An AI agent processes inbound estate emails (support@, accounts@, etc.). It classifies intent (payment proof, complaint, statement request, maintenance).
- **NLP Extraction:** Extract key data (member name, invoice no., amount) using RAG or LLM with estate knowledge base.
- **Action Workflow:** Based on email content, the AI can update records (e.g. record a payment when proof is sent), or draft reply emails (e.g. sending requested statement) for human approval.  
- **Escalation:** Auto-escalate overdue reminders or unresolved tickets.  
- **Chat Assistant:** EstateGPT - a conversational interface for members/board to query the system in natural language (e.g. "What is my arrears?", "Generate June contributions report.").

**Components:**

- **Backend:** `EmailService` ingesting via IMAP/SMTP. Integrated with OpenAI GPT or local LLM.  
- **DB:** Tables for email messages, parsed entities, templates.  
- **Knowledge Base:** Vector store of policies, Excel rules, FAQs for RAG.  
- **Frontend:** Admin UI showing inbox with AI-suggested actions, drafts pending send. Chat widget for members.
- **Security:** Ensure emails are sanitized, attachments scanned for malware.

---

## UI Design & Tokens <a name="ui-design"></a>

The user interface follows a **modern enterprise SaaS style**, with a **forest green** and **silver/white** palette, matching the SilverBirch branding. Example token definitions:

| Token               | Example Value | Use                        |
|---------------------|--------------:|----------------------------|
| **Primary**         | `#013220`     | Header bg, buttons (forest green) |
| **Secondary**       | `#C0C0C0`     | Card bg, accents (silver)  |
| **Accent**          | `#35A839`     | Links, highlights (Safaricom green) |
| **Background**      | `#F9F9F9`     | App background (off-white) |
| **Text Primary**    | `#222222`     | Main text (dark)           |
| **Text Secondary**  | `#555555`     | Subtext (gray)            |
| **Success**         | `#4CAF50`     | Success messages (green)  |
| **Warning**         | `#FFC107`     | Warnings (amber)           |
| **Danger**          | `#E53935`     | Errors (red)               |

**Typography:** Use a clean sans-serif like *Inter* or *Open Sans*. Example sizes: H1 32px, H2 24px, Body 16px, with comfortable spacing. The UI uses **TailwindCSS** and **shadcn/ui** components for consistency. 

**Animations:** Framer Motion for subtle effects (page transitions, expanding charts, hover cards). Use skeleton loaders for table data. 

**UI Components & Pages:** The design system includes reusable components (modals, tables, form fields, charts). Key pages/screens:
- **Login / MFA:** Secure login with email/MFA. 
- **Admin Dashboard:** Summaries of members, finances, alerts. 
- **Import Center:** Drag-drop area and preview table for Excel/QuickBooks import. 
- **Member Portal (Mobile-friendly):** Member dashboard with balances, statements, maintenance requests. 
- **Committee Portal:** Dashboards for collection performance, audit flags, security feeds. 
- **Forms:** Many input forms (member create, payment entry, complaint form).

---

## API Specification (OpenAPI Samples) <a name="api-spec"></a>

The system exposes a versioned REST API. Below are sample endpoint definitions following OpenAPI 3.0 conventions:

- **Authentication:** `POST /auth/login` (returns JWT).
- **Get Member Contributions:**  
  ```
  GET /api/members/{memberId}/contributions
  Parameters: memberId (path)
  Responses:
    200: 
      content: application/json
      schema: array of Contribution objects
  ```
  (Follows OpenAPI example pattern.)

- **Upload Excel File:**  
  ```
  POST /api/imports/excel
  Content-Type: multipart/form-data
  Request: file: Excel (.xlsx)
  Responses: 
    201 Created (import record), or 400 with error details.
  ```

- **CCTV Cameras List:**  
  ```
  GET /api/security/cameras
  Authorization: Board token required
  Response: 200 OK
    [
      { "id": 1, "location": "Gate A", "liveStreamUrl": "rtsp://..." },
      ...
    ]
  ```

- **Submit Maintenance Request:**  
  ```
  POST /api/maintenance
  Body: { category: "Plumbing", description: "Leaking pipe", images: [...] }
  Returns: 201 with new request ID.
  ```

Each endpoint includes request/response schemas. For brevity, only examples are sketched here; the full OpenAPI spec will be provided in YAML/JSON in the repository. All endpoints support JSON and proper HTTP codes.

---

## AI Modules <a name="ai-modules"></a>

The platform includes **AI agents** for continuous auditing and insights. Key AI modules:

- **Data Quality AI:** Checks imported data for missing fields, duplicates, invalid dates, outliers. Flags any import anomalies.
- **Formula Audit AI:** Scans Excel-derived formulas for inconsistencies (e.g. overridden cells, broken references) and ensures backend logic matches. Uses the stored formula text for comparison. 
- **Reconciliation AI:** Compares summaries (Excel totals vs DB sums) to detect discrepancies. E.g. "Total contributions due this month in DB doesn't match Excel".
- **Defaulter Risk AI:** Uses ML on payment history to predict which members are likely to default. Could use logistic regression on features like past arrears, payment delays.
- **Cashflow Forecast AI:** Time-series forecasting (e.g. ARIMA or Prophet) for next 3–6 months of receipts and expenses, to alert on possible shortfalls.
- **Email/Communication AI:** As above, processes inbound emails and suggests responses.
- **Executive Insights (NLG):** Generates natural-language summary reports (e.g. "In Q2, collections improved by 5% over Q1..." or "Unusual spike in water bills in July").

These AI components run as separate microservices (possibly containerized). They integrate with the data store and the openAI API (or on-prem LLM). All findings are stored in `ai_findings` with severity (info/warning/critical) and explanations. Committee dashboards display these findings with color-coded alerts.

---

## Integration Engines <a name="ingestion-engines"></a>

### Excel Import & Formula Engine

As detailed above, this engine ingests entire workbooks. It preserves **all data and formulas**. For each formula cell, the original Excel formula is saved in the `excel_cells` table alongside its computed value. The **Formula Translation Engine** ensures that each formula is implemented in backend code; for auditability, we also store a human-readable description of what it does.

**Example:** If the Excel had in cell D2 the formula `=IF(C2>0, B2*0.05, 0)`, we store that string and implement in code:
```python
if row.c2 > 0:
    d2 = row.b2 * 0.05
else:
    d2 = 0
```
An audit trail links this calculation to the final value.

### QuickBooks Integration

We integrate with **QuickBooks Online** via Intuit's API. This allows importing existing accounting data:
- **QuickBooks Customers ↔ Members** (map by email or name).  
- **Invoices/Bills** ↔ we can import external incomes/expenses.  
- **Payments** ↔ import or sync to reconcile accounts.  
- **Chart of Accounts** ↔ map to our expense categories.

The QuickBooks sync runs on demand (and can be scheduled). OAuth2 is used for authentication. We use Intuit's sandbox first for testing. The system can operate with or without QuickBooks; it's an optional integration for estates already using that system.

---

## Security & Governance <a name="security"></a>

Security is paramount given sensitive financial and personal data. Key points:

- **Authentication & RBAC:** All users authenticate (email/MFA). Roles include *SuperAdmin, Admin, Finance, Committee/Board, Security, Member*. Access to each API/UI route is restricted. For example, only Committee roles can view security cameras or audit reports.
- **Encryption:** All data in transit uses TLS. Sensitive fields (IDs, financials) are encrypted at rest in the database (PostgreSQL transparent encryption or application-level encryption for PII). CCTV streams use SRTP/DTLS. Backups are encrypted.
- **Data Protection (Kenya DPA):** The design implements privacy by design. Only necessary personal data is collected. Users can exercise rights (request data deletion). We provide mechanisms for data portability (CSV export).
- **CCTV Compliance:** The estate keeps CCTV footage only for a lawful purpose. Board members can view cameras for security; all access is logged. According to a Kenyan draft CCTV policy, private CCTV must respect privacy. We enforce minimum necessary access and share footage with law enforcement only via documented requests.
- **Audit Logging:** Every critical action is logged (who changed rules, who approved budgets, who accessed private data). Logs are immutable and retained per policy.
- **Secure Coding:** Input validation to prevent SQL injection, XSS, CSRF. File uploads are scanned for malware. Payment endpoints protect against replay attacks (use nonces).
- **Infrastructure Security:** Deploy in a secure VPC, with security groups/firewalls. Use IAM roles for services. Compliance with ISO27001-like best practices.
- **Third-Party Compliance:** For MPESA, we adhere to Safaricom's security requirements. For SMS/Email, use trusted providers with TLS.

Citing compliance, the **Kenya Data Protection Act** requires encryption and breach recovery plans. We incorporate these by encrypting PII, maintaining backups to restore after an incident, and updating controls regularly.

---

## DevOps & Deployment <a name="devops"></a>

- **Containers:** All services (backend APIs, AI workers, frontend) are Dockerized. Images stored in a registry.  
- **Orchestration:** Kubernetes (or Docker Swarm) deployment YAMLs for each service. Horizontal autoscaling (e.g. 3 replicas min).  
- **CI/CD:** GitHub Actions pipeline: on push to `main`, build images, run tests, then deploy to staging. Promotion to production with manual approval.  
- **Environments:** `dev`, `staging`, `production`. Use config files/secrets management (e.g. GitHub Secrets or Vault) for environment-specific values (DB credentials, API keys).  
- **Monitoring:** Centralized logging (ELK or CloudWatch), metrics (Prometheus/Grafana), alerts for service downtime or errors.  
- **Backups:** Automated daily DB backups; weekly full blob snapshots. Test restoration quarterly.  

This infrastructure supports a robust, production-grade deployment. We would deploy on a Kenyan cloud region (e.g. Azure Africa region or AWS Johannesburg) for data sovereignty.

---

## Testing Strategy <a name="testing"></a>

We will implement comprehensive testing:

- **Unit Tests:** For all business logic (Excel formula conversions, contribution calculations, penalty rules). Achieve ~90%+ coverage on finance code.  
- **Integration Tests:** Test end-to-end flows (e.g. uploading an Excel and verifying DB, payment flows with a sandbox MPESA).  
- **End-to-End UI Tests:** Use Cypress or Selenium to simulate user interactions (login, data entry, report generation).  
- **Regression Tests:** Automated tests for critical paths (member creation, billing cycle run).  
- **API Tests:** Using tools like Postman/Newman, test all API endpoints with valid/invalid data.  
- **Security Tests:** Static code analysis (e.g. SonarQube), vulnerability scans on Docker images. Penetration testing for web frontends (OWASP Top 10).  
- **AI Validation:** For each AI module, run sanity checks. E.g. give FormulaAudit AI known discrepancies and ensure it flags them.

**Quality Gates:** The CI pipeline fails if tests do not pass or coverage drops. Manual review is required for all production deployments.

---

## Cost Estimate Tables <a name="costs"></a>

We estimate effort and cost in Kenyan Shillings (KES). One developer-day is roughly **KES 20,000** (USD ~160) for estimation. Below is a breakdown by phase/module.

| Phase/Module                      | Effort (pd) | Dev Cost (KES)       | Description                                |
|-----------------------------------|-----------:|--------------------:|--------------------------------------------|
| **UI/UX Design**                  |        50  | KES 1,000,000        | Visual design, branding, user flows        |
| **Frontend (Web + PWA)**          |       120  | KES 2,400,000        | Next.js/Tailwind app, pages, components    |
| **Mobile App (React Native)**     |        80  | KES 1,600,000        | Mobile UI + offline PWA features           |
| **Backend Core (API, Auth)**      |       100  | KES 2,000,000        | FastAPI/NestJS, auth, user management      |
| **Database Design & Migrations**  |        40  | KES 800,000          | Schema, ERD, migration scripts             |
| **Excel Import Engine**           |        40  | KES 800,000          | Parsing, mapping, validation              |
| **Formula Translation**           |        50  | KES 1,000,000        | Converting formulas to code, tests         |
| **Contribution & Charges Logic**  |        60  | KES 1,200,000        | Business rules implementation             |
| **Payments & M-PESA**             |        60  | KES 1,200,000        | Daraja integration, payment workflows     |
| **QuickBooks Integration**        |        40  | KES 800,000          | OAuth2 setup, data mapping                |
| **Finance/Accounting Module**     |        40  | KES 800,000          | Income/expense tracking, reports         |
| **CCTV & Security Module**        |        80  | KES 1,600,000        | Camera integration, SOC UI                |
| **Visitor/Gate Module**           |        30  | KES 600,000          | Gate logs, visitor registration           |
| **Maintenance/Complaints Module**   |        30  | KES 600,000          | Ticketing system                         |
| **Email/Chat Agent**              |        70  | KES 1,400,000        | NLP models, email workflows             |
| **Analytics & AI**                |       100  | KES 2,000,000        | ML models, dashboards                     |
| **DevOps & Infrastructure**       |        50  | KES 1,000,000        | Docker/K8s, CI/CD pipelines               |
| **Testing & QA**                  |        50  | KES 1,000,000        | Test suites, load testing                 |
| **Documentation/Training**        |        30  | KES 600,000          | Guides, manuals                          |
| **Project Management**            |        20  | KES 400,000          | Meetings, agile sprints                  |
| **Contingency (~15%)**            |            | **KES 1,800,000**    | For unknowns and scope changes           |
| **_Total Estimate_**              |     1040  | **KES 20,800,000**   | (approx. USD 152k)                        |

**Assumptions:** These are rough estimates. Actual costs depend on team rates and exact scope. Development overhead (infrastructure, license) is in addition. We assume a team of 4-6 developers over ~6–9 months.

**Monthly Operating Costs (estimates):**

| Item                     | Monthly Cost (KES) | Notes                                |
|--------------------------|------------------:|--------------------------------------|
| Cloud Hosting (VM/DB)    |        50,000–80,000 | PostgreSQL, Redis, App server        |
| Storage (Excel/Backup)   |        10,000–30,000 | S3 or Blob for files and backups    |
| AI/ML API Usage         |        20,000–100,000 | OpenAI tokens or ML infra           |
| SMS/Email services       |        10,000–20,000 | Twilio/SMS API, email sending      |
| Monitoring & Logging     |         5,000–15,000 | (Datadog/CloudWatch etc.)         |
| Misc (support)           |         5,000–10,000 |                                      |
| **Total**                | **KES 100,000–255,000** | (depending on usage and scale)    |

These assume moderate usage for a 300-member estate. Costs scale up with volume (more members, cameras, AI usage).

---

## Implementation Roadmap & Phases <a name="roadmap"></a>

We propose a phased agile rollout:

1. **Phase 1 – Core Setup (2 weeks):**  
   - Finalize architecture, tech stack, dev environment, CI/CD.  
   - Implement core repository structure and empty modules.  
   - Setup DB and basic User/Role auth (demo API).  

2. **Phase 2 – Member & Plots (2 weeks):**  
   - Develop Member and Plot management (API + UI).  
   - Basic front-end for listing/creating members.  
   - DB migrations.  
   - Unit tests & QA.

3. **Phase 3 – Contribution Engine (4 weeks):**  
   - Implement contribution plans & logic.  
   - Billing cycle generation job.  
   - Member balance calculation.  
   - UI for viewing charges.  
   - Formula engine begins work in parallel.

4. **Phase 4 – Payments & M-PESA (3 weeks):**  
   - Integrate Daraja APIs (sandbox).  
   - Payment endpoints and DB models.  
   - UI "Pay" flows.  
   - Email receipt generation.  
   - Start Analytics pipeline.

5. **Phase 5 – Excel Import & QuickBooks (4 weeks):**  
   - Upload interface and parse logic.  
   - Store raw data and map to DB.  
   - Implement formula translation (with test cases).  
   - QuickBooks sync setup and mapping.

6. **Phase 6 – Service Charges & Expenses (3 weeks):**  
   - Service charge schedules and carry-forward.  
   - Expenses module CRUD and reports.  
   - Finance dashboard (charts).  
   - Begin CCTV module.

7. **Phase 7 – CCTV & Security (4 weeks):**  
   - Integrate one or two camera streams.  
   - SOC dashboard prototype (image grid, incident log).  
   - Gate/visitor logging forms.  
   - Board roles UI (security access).

8. **Phase 8 – Maintenance & Email AI (4 weeks):**  
   - Build maintenance/complaints tickets.  
   - Ingest email and AI draft responses (rudimentary).  
   - Chat assistant stub (RAG setup).

9. **Phase 9 – Analytics & AI Expansion (4 weeks):**  
   - Develop ML models (payments forecast, risk scoring).  
   - Dashboards for KPIs.  
   - Complete AI features (natural language insights, email automation).

10. **Phase 10 – Finalize UI, Testing, Deployment (3 weeks):**  
    - Polish UI, animations, responsive fixes.  
    - Write remaining unit/integration tests.  
    - Conduct security and performance testing.  
    - Prepare deployment scripts and documentation.

11. **Phase 11 – Pilot & Training (2 weeks):**  
    - Onboard a test batch of estate users.  
    - Gather feedback; fix critical issues.  
    - Provide admin training.  

12. **Phase 12 – Go-Live:**  
    - Migration: Import historical data (Excel) into system.  
    - Cutover to live (monitor first month closely).  

Each sprint (~2 weeks) ends with a demo to stakeholders. The final roadmap includes a detailed sprint-by-sprint plan.

---

## GitHub Repository Structure <a name="repo-structure"></a>

The `Estate-Manager` monorepo is organized as:

```
Estate-Manager/
├── .github/                # CI/CD, issue templates
├── docs/                   # Architecture docs, API specs, designs
├── backend/
│   ├── src/                # FastAPI/NestJS app code
│   ├── tests/              # Unit and integration tests
│   ├── Dockerfile
│   └── requirements.txt or package.json
├── frontend/
│   ├── src/                # Next.js React app
│   ├── public/             # Static assets (logo, images)
│   ├── components/
│   ├── pages/
│   ├── styles/
│   └── tailwind.config.js
├── mobile/                 # React Native or PWA app
├── database/               # Database schema and migrations
│   ├── migrations/
│   └── init.sql
├── ai/                     # AI services and agents
├── security/               # Security module
├── analytics/              # Analytics engine
├── etl/                    # ETL pipeline
├── reporting/              # Reporting engine
├── notifications/          # Notification system
├── communications/         # SMS, WhatsApp, Email
├── governance/             # Board management
├── finance/                # Financial module
├── maintenance/            # Maintenance module
├── visitor/                # Visitor management
├── gate/                   # Gate control
├── cctv/                   # CCTV integration
├── documents/              # Document management
├── knowledgebase/          # Knowledge base
├── integrations/           # Third-party integrations
├── quickbooks/             # QuickBooks import
├── excel/                  # Excel import engine
├── emails/                 # Email system
├── chat/                   # Chat assistant
├── rag/                    # RAG system
├── workflows/              # Workflow automation
├── monitoring/             # Monitoring & observability
├── scripts/                # Utility scripts
└── tests/                  # Test suite
```

Each subfolder corresponds to an AI agent prompt in the next section. For example, `backend/src` code is generated by the **Backend Agent** using one of the prompts. We ensure modular design so each domain (members, payments, etc.) can be worked on independently.

---

## AI Agent Prompt Library <a name="ai-prompts"></a>

Below are **50+ AI coding agent prompts**, one per major module/file, crafted so an AI engineer agent can generate code directly. These prompts should be copy-pasted into an AI IDE (ChatGPT, Claude, etc.). Each prompt is focused on building a specific component:

1. **01_Project_Setup.md**: "You are a DevOps Lead. Set up the GitHub monorepo with frontend, backend, mobile folders. Configure CI/CD pipelines using GitHub Actions to build/test/deploy each. Include dockerization."
2. **02_System_Architecture.md**: "You are a Solution Architect. Produce diagrams (Mermaid) and description for frontend-backend-AI architecture (as above)."
3. **03_Database_Architecture.md**: "You are a DB Architect. Design the PostgreSQL schema and ER diagrams for all entities (members, plots, contributions, etc.) as described."
4. **04_Excel_Import.md**: *Excel Import Engine prompt* (see above).
5. **05_Formula_Engine.md**: *Formula Translation prompt*.
6. **06_Member_Service.md**: *Member/Plot module prompt*.
7. **07_Authentication.md**: "You are a Backend Engineer. Implement user authentication with JWT, password hashing, refresh tokens, and RBAC. Create User and Role models."
8. **08_Plot_Service.md**: "Implement Plot service: CRUD for plots, including ownership assignments. Ensure validation."
9. **09_Contribution_Service.md**: *Contribution Engine prompt*.
10. **10_ServiceCharge_Service.md**: *Service Charge module prompt*.
11. **11_Payment_Service.md**: *Payments/M-PESA prompt*.
12. **12_QuickBooks_Integration.md**: "You are an Integration Engineer. Build QuickBooks sync: OAuth flow, import customers, invoices, payments. Map QuickBooks fields to our schema."
13. **13_Finance_Service.md**: *Finance Dashboard prompt* (partial).
14. **14_Reporting_Service.md**: *Reporting module prompt*.
15. **15_CCTV_Service.md**: *Security Operations Center prompt*.
16. **16_VisitorService.md**: *Gate/Visitor module prompt*.
17. **17_Maintenance_Service.md**: *Maintenance/Complaints prompt*.
18. **18_Email_Service.md**: *Email Agent prompt*.
19. **19_Chat_Assistant.md**: "You are an AI Developer. Implement the chat assistant (RAG). Build a backend that handles user questions using OpenAI (or Llama) and a vector DB of estate docs. Provide endpoints for chat queries."
20. **20_Analytics_Service.md**: *Analytics module prompt*.
21. **21_Security_Camera_UI.md**: "You are a Security Architect. Harden the application: implement input sanitization, enforce HTTPS, configure security headers, CSRF tokens, and audit logs for critical APIs."
22. **22_RBAC.md**: "Implement Role-Based Access Control. Map the roles (Admin, Finance, Committee, Member) to permissions in code. Use middleware to guard routes."
23. **23_Audit_Logging.md**: "Instrument all key services with audit logging. Log user ID, action, timestamp. Store in `audit_logs` table."
24. **24_API_Documentation.md**: "Create OpenAPI (Swagger) spec files based on implemented endpoints. Include example request/response. Set up Swagger UI."
25. **25_API_Membership.md**: "Generate sample API endpoints (OpenAPI YAML) for member management (GET/POST/PUT /members). Include parameters and schemas."
26. **26_API_Contributions.md**: "Generate API spec for contributions endpoints (list contributions, create, pay)."
27. **27_API_Payments.md**: "Generate API spec for payments (initiate MPESA, confirm, list transactions)."
28. **28_API_Security.md**: "Generate API spec for CCTV and visitor (list cameras, log incident)."
29. **29_Frontend_Admin_Dash.md**: *Admin Dashboard prompt* (from earlier answer).
30. **30_Frontend_Member_Portal.md**: *Member Portal prompt* (from earlier).
31. **31_Frontend_Mobile_App.md**: *Mobile App UI prompt*.
32. **32_Frontend_Members.md**: *Member Management UI prompt*.
33. **33_Frontend_Plots.md**: *Property Management UI prompt*.
34. **34_Frontend_Contributions.md**: *Contributions UI prompt*.
35. **35_Frontend_ServiceCharges.md**: *Service Charge UI prompt*.
36. **36_Frontend_Payments.md**: *Payments UI prompt*.
37. **37_Frontend_Expenses.md**: *Expenses UI prompt*.
38. **38_Frontend_Reports.md**: *Reporting UI prompt*.
39. **39_Frontend_CCTV.md**: *SOC Dashboard UI prompt*.
40. **40_Frontend_Visitor.md**: *Visitor/Gate UI prompt*.
41. **41_Frontend_Maintenance.md**: *Maintenance UI prompt*.
42. **42_Frontend_Settings.md**: "Build the Settings/Admin page (users, roles, estate config, M-PESA keys)."
43. **43_Design_System.md**: *Master UI Design System prompt*.
44. **44_Mobile_Features.md**: *Mobile App prompt*.
45. **45_Notification_Service.md**: "Implement in-app and push notifications: endpoints to send notifications for due payments, incidents, etc. Include SMS/WhatsApp stubs."
46. **46_WhatsApp_Integration.md**: "Integrate WhatsApp API (e.g. Twilio) to send member reminders and alerts."
47. **47_Security_Camera_UI.md**: "Frontend for camera feeds: layout showing grid of RTSP streams."
48. **48_Governance_Module.md**: "Implement Board governance: allow Board roles to create/rescind policies, vote on dues changes, view meeting minutes."
49. **49_DevOps_CI_CD.md**: "Setup GitHub Actions: YAML files for building, testing, deploying backend, frontend, mobile."
50. **50_Testing_Strategy.md**: "Write test plans and examples: show how to write unit tests for a calculation function, integration test for upload API."
51. **51_Documentation.md**: "Generate developer documentation: architecture overview, setup guide, API reference, data model docs."

*(Each prompt should be adapted for the specific AI tool and may assume the dependencies to import.)*

### Final Frontend Prototype Prompt

After generating all components, a final prompt creates a working HTML/TSX prototype:

```
You are a Senior Frontend Engineer. Using Next.js, TypeScript, and Tailwind, build a fully functional prototype of the SilverBirch Estate Management UI. 
- Use the SilverBirch logo and the green/silver color scheme.
- Include pages: Login, Admin Dashboard, Member Portal Dashboard, Contributions table, CCTV view (static image), Reports page.
- Use placeholder data (dummy API calls).
- Implement responsive design and basic animations.
- This prototype will be for board presentation; focus on look and feel.
```

This prompt yields a self-contained frontend demo that can be deployed or shown to stakeholders.

---

## Assumptions <a name="assumptions"></a>

- **Membership Size:** We assume ~300–500 members initially (scaling to 1,000+). Architecture can handle growth.  
- **Hosting:** Use a Kenyan cloud region for data residency (Azure or AWS Johannesburg).  
- **Excel Complexity:** We assume Excel sheets follow consistent templates (no macros). Unrecognized formulas will be flagged.  
- **Connectivity:** Estate has reliable internet for cloud access and API calls (including Safaricom and QuickBooks).  
- **Regulation:** We assume Kenya's draft CCTV policy will finalize in a way that allows gated communities to operate CCTV with reasonable privacy safeguards.  
- **Exchange Rate:** KES costs are approximate; conversions at ~150 KES/USD.  
- **Team Rates:** KES/day rates assume a mix of senior and mid-level developers.

If any assumption changes (e.g. needing offline capability, or integration with KRA tax portals), adjustments would be made.

---

## References <a name="references"></a>

- Safaricom Daraja API for M-PESA integration  
- Kenya Data Protection Act 2019 (official text)  
- Kenya draft CCTV Policy (CIPIT analysis)  
- Intuit QuickBooks API docs  
- Monorepo vs Polyrepo discussion (architecture)  
- Enterprise AI platform architecture (LinkedIn)  
- Swagger/OpenAPI guide  
- Example microservices architecture principles  

These sources support design choices (e.g. API style, compliance). In practice, we will also consult Safaricom and ODPC official guidelines directly for up-to-date compliance requirements.

---

## Deliverables & Final Checklist <a name="deliverables"></a>

The final deliverables will include:

1. **Architecture Documentation:** Diagrams (C4), design rationale.  
2. **Database Schema:** ER diagrams, SQL migration scripts.  
3. **API Specification:** OpenAPI/Swagger files.  
4. **Backend Code:** All services (auth, members, contributions, etc.) with tests.  
5. **Frontend Code:** Next.js app, fully responsive pages with example data.  
6. **Mobile/PWA Code:** React Native or web PWA code.  
7. **Excel Import Engine:** Parser and normalization code with tests.  
8. **Formula Engine:** Code for formulas and mapping doc.  
9. **Security Implementation:** Auth, RBAC, CCTV integration, audit logs.  
10. **DevOps:** Dockerfiles, k8s manifests, CI/CD configs.  
11. **Testing:** Automated test suites with coverage reports.  
12. **Documentation:** README, developer guide, API docs, user manuals, deployment guide.  
13. **Cost Analysis:** Tables of build and run costs (above).  
14. **Project Plan:** Roadmap, sprint plan.  
15. **Build Checklist:** A final QA checklist (e.g. "All formulas verified", "Compliance review done", "Accessibility checked").

**Final Build Checklist (must be validated):**

- [ ] All Excel data imported and reconciled (no loss).  
- [ ] All original formulas re-implemented and tested.  
- [ ] Member/Plot CRUD functioning; duplicate prevention.  
- [ ] Contribution & penalty logic matches Excel results.  
- [ ] Service charges correctly carried over.  
- [ ] M-PESA payments can be initiated and recorded.  
- [ ] QuickBooks sync (if enabled) brings in accurate data.  
- [ ] All user roles and permissions enforced.  
- [ ] CCTV feeds display only to board roles; logs in place.  
- [ ] Data encryption and backups verified.  
- [ ] AI audit reports have been triggered on sample data.  
- [ ] All APIs have example calls in Swagger UI.  
- [ ] Responsive UI across desktop/mobile browsers.  
- [ ] Critical tests passing (CI green).  
- [ ] Documentation complete for developers and users.