import base64
import json
import logging
import mimetypes
import os
import re
from datetime import datetime
from urllib.parse import urlencode, urlparse

from odoo import http
from odoo.http import request
from odoo.tools.misc import file_open


def _normalize_host_entry(raw):
    val = (raw or '').strip().lower()
    if not val:
        return ''
    if '://' in val:
        parsed = urlparse(val)
        val = parsed.netloc or parsed.path
    return val.split('/')[0].strip()


def _strip_port(netloc):
    if not netloc:
        return ''
    if netloc.startswith('[') and ']' in netloc:
        return netloc.split(']')[0] + ']'
    return netloc.split(':', 1)[0]

_logger = logging.getLogger(__name__)

STATIC_IMG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'src', 'img')

ACADEMY_COURSES = [
    {
        'xmlid': 'channel_course_1',
        'slug': 'odoo-navigation-core-operations',
        'title': 'Odoo Navigation, Dashboards & Core Operations',
        'track': 'functional',
        'track_label': 'Functional Track',
        'level': 'Beginner Friendly',
        'modules': '09 Lessons',
        'duration': '14h 30m',
        'seats': 'Online + Live Labs',
        'rating': '4.9',
        'reviews': '128',
        'tuition': 'UGX 850,000',
        'old_tuition': 'UGX 1,100,000',
        'instructor': 'Grace Namukasa',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_2.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_1.jpg',
        'cover_file': 'courses/course_1.jpg',
        'summary': (
            'Master Odoo workspaces, multi-company navigation, custom filters, pivot analytics, '
            'Chatter collaboration, and everyday ERP workflows on live cloud sandboxes.'
        ),
        'topics': [
            'Master Odoo app switcher, Kanban, List, Pivot & Graph dashboards',
            'Configure multi-company switching, user defaults & Chatter workflows',
            'Build saved search filters, Excel exports & scheduled activities',
            'Hands-on online cloud sandbox drills across Contacts, CRM & Sales',
        ],
        'sections': [
            (
                'Module 1: Odoo Workspace & Smart Navigation',
                [
                    ('Odoo Unified Interface, Apps & Global Search Mastery', 0.75, True,
                     '<p>Learn how Odoo organizes Contacts, Sales, Inventory, Accounting, and Projects inside one unified database, including keyboard shortcuts and quick command palette navigation.</p>'),
                    ('Kanban, List, Calendar, Pivot & Cohort Views in Practice', 1.25, True,
                     '<p>Build instant management dashboards online using Odoo Pivot tables, grouped filters, favorite presets, and one-click spreadsheet exports.</p>'),
                    ('Chatter Collaboration, Followers & Automated Activities', 1.0, False,
                     '<p>Track every customer email, internal note, attachment, and scheduled call/meeting directly on business documents so nothing falls through the cracks.</p>'),
                ],
            ),
            (
                'Module 2: Users, Contacts & Multi-Company Essentials',
                [
                    ('Partner Master Data Hygiene: Customers, Vendors & Tags', 1.5, False,
                     '<p>Structure B2B vs. B2C partner records, child contacts, delivery addresses, and duplicate merging rules across an enterprise database.</p>'),
                    ('User Preferences, Timezones, Signatures & Language Setup', 1.0, False,
                     '<p>Configure personal inbox routing, notification preferences, and company switcher rules for distributed online teams.</p>'),
                    ('Live Online Sandbox Assessment: Core User Operations', 1.5, False,
                     '<p>Complete a guided real-world business simulation logging customer inquiries, updating partner records, and exporting a weekly pipeline report.</p>'),
                ],
            ),
            (
                'Module 3: Document Templates & Everyday Productivity',
                [
                    ('Document Chatter Attachments & PDF Portal Previews', 1.0, False,
                     '<p>Share interactive quotations and invoices with clients online via Odoo customer portal links.</p>'),
                    ('Excel/CSV Import & Export Templates Without Errors', 1.5, False,
                     '<p>Prepare clean CSV/XLSX sheets, map external IDs, and test dry-run imports safely before committing live data.</p>'),
                    ('Module Capstone: Daily Operations Playbook', 2.0, False,
                     '<p>Deliver a repeatable SOP checklist for onboarding new staff onto Odoo in less than 48 hours.</p>'),
                ],
            ),
        ],
    },
    {
        'xmlid': 'channel_course_2',
        'slug': 'business-process-implementation',
        'title': 'End-to-End Business Process Implementation',
        'track': 'functional',
        'track_label': 'Functional Track',
        'level': 'Consultant Core',
        'modules': '09 Lessons',
        'duration': '22h 00m',
        'seats': 'Online + Live Labs',
        'rating': '4.9',
        'reviews': '96',
        'tuition': 'UGX 1,250,000',
        'old_tuition': 'UGX 1,500,000',
        'instructor': 'Sarah Nabukenya',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_4.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_2.jpg',
        'cover_file': 'courses/course_2.jpg',
        'summary': (
            'Map real-world Lead-to-Cash, Procure-to-Pay, multi-warehouse stock routes, and '
            'project delivery flows into clean, scalable Odoo implementations.'
        ),
        'topics': [
            'Lead-to-Cash: CRM pipelines, Quotations, Pricelists & Subscriptions',
            'Procure-to-Pay: Purchase RFQs, Vendor Bills & Three-Way Matching',
            'Multi-warehouse stock routes, reordering rules & barcode operations',
            'Client discovery workshops, gap analysis & UAT go-live sign-off',
        ],
        'sections': [
            (
                'Module 1: Lead-to-Cash & Commercial Operations',
                [
                    ('CRM Pipeline Design, Lead Scoring & Automated Assignment', 1.5, True,
                     '<p>Configure multi-team sales stages, UTM campaign tracking, and automated salesperson assignment rules for growing sales organizations.</p>'),
                    ('Quotations, Optional Products, Pricelists & Discounts', 2.0, True,
                     '<p>Build tiered wholesale/retail pricelists, quotation templates, and online e-signature approval links.</p>'),
                    ('Sales-to-Project & Service Timesheet Billing Flows', 2.0, False,
                     '<p>Trigger project tasks automatically from confirmed sales orders and invoice milestone or timesheet hours accurately.</p>'),
                ],
            ),
            (
                'Module 2: Procurement & Warehouse Logistics',
                [
                    ('Reordering Rules, Make-to-Order & Vendor Pricelists', 2.0, False,
                     '<p>Automate purchase RFQs based on minimum stock thresholds, lead times, and preferred supplier contracts.</p>'),
                    ('Three-Way Matching: PO, Receipt & Vendor Bill Controls', 2.0, False,
                     '<p>Prevent over-billing by reconciling ordered, received, and billed quantities automatically.</p>'),
                    ('Multi-Step Warehouse Transfers, Lots & Serial Traceability', 2.5, False,
                     '<p>Design 2-step and 3-step pick-pack-ship warehouse routes with full batch/expiry tracking.</p>'),
                ],
            ),
            (
                'Module 3: Consulting Methodology & Go-Live Execution',
                [
                    ('Running Online Client Discovery & Gap-Fit Workshops', 2.0, False,
                     '<p>Translate messy spreadsheets and client pain points into crisp Odoo Standard vs. Custom gap specifications.</p>'),
                    ('Writing UAT Test Scripts & Training End-Users Remotely', 2.0, False,
                     '<p>Build sign-off scenarios covering sales, stock, and finance before switching a company live.</p>'),
                    ('Implementation Capstone: Full Distribution Company Setup', 3.0, False,
                     '<p>Configure a complete distribution tenant online from scratch and pass mentor review.</p>'),
                ],
            ),
        ],
    },
    {
        'xmlid': 'channel_course_3',
        'slug': 'system-configuration-studio',
        'title': 'System Configuration, Security & Odoo Studio',
        'track': 'functional',
        'track_label': 'Functional Track',
        'level': 'Intermediate',
        'modules': '09 Lessons',
        'duration': '18h 15m',
        'seats': 'Online + Live Labs',
        'rating': '4.8',
        'reviews': '84',
        'tuition': 'UGX 1,100,000',
        'old_tuition': 'UGX 1,350,000',
        'instructor': 'Grace Namukasa',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_2.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_3.jpg',
        'cover_file': 'courses/course_3.jpg',
        'summary': (
            'Configure role-based security rules, automated server actions, approval matrices, '
            'custom fields, and branded QWeb PDF reports using Odoo Studio.'
        ),
        'topics': [
            'Design role-based Access Control Lists (ACLs) & Record Rules',
            'Build no-code Automated Actions, approval chains & Email Templates',
            'Customize views, relational fields & PDF reports with Odoo Studio',
            'Configure multi-company visibility, domain filters & audit trails',
        ],
        'sections': [
            (
                'Module 1: Security Groups, ACLs & Record Rules',
                [
                    ('Understanding Odoo User Groups & Inheritance Hierarchies', 1.5, True,
                     '<p>Map organizational job roles cleanly to Odoo access groups without over-granting administrator rights.</p>'),
                    ('Configuring Model ACLs & Domain-Based Record Rules', 2.0, True,
                     '<p>Restrict records by branch, warehouse, or salesperson so teams only access what they own.</p>'),
                    ('Auditing Security & Troubleshooting AccessError Messages', 1.5, False,
                     '<p>Read Odoo access error diagnostics and fix missing read/write/create rules rapidly.</p>'),
                ],
            ),
            (
                'Module 2: Automation Rules & Approval Workflows',
                [
                    ('Triggering Automated Actions on Create, Write & Time Conditions', 2.0, False,
                     '<p>Auto-assign reviewers, create follow-up activities, and send escalation alerts when orders exceed thresholds.</p>'),
                    ('Dynamic QWeb Email & WhatsApp-Ready Notification Templates', 1.5, False,
                     '<p>Craft personalized transactional templates pulling live customer, invoice, and delivery placeholders.</p>'),
                    ('Multi-Level Approval Rules Without Custom Code', 2.0, False,
                     '<p>Implement budget and discount approval gates cleanly inside standard workflows.</p>'),
                ],
            ),
            (
                'Module 3: Odoo Studio & Custom Reports',
                [
                    ('Adding Custom Fields, Tabs, Smart Buttons & Conditional Views', 2.0, False,
                     '<p>Extend standard Odoo forms cleanly while avoiding brittle view overrides across upgrades.</p>'),
                    ('Branded Quotation & Invoice PDF Report Customization', 2.5, False,
                     '<p>Design sharp company headers, custom bank/mobile-money payment blocks, and tax breakdowns.</p>'),
                    ('Configuration Capstone: Secure Multi-Branch Setup', 2.5, False,
                     '<p>Configure a two-branch enterprise instance with isolated branch permissions and automated alerts.</p>'),
                ],
            ),
        ],
    },
    {
        'xmlid': 'channel_course_4',
        'slug': 'accounting-core-applications',
        'title': 'Odoo Accounting, Taxes & Financial Reporting',
        'track': 'functional',
        'track_label': 'Functional Track',
        'level': 'Finance & ERP',
        'modules': '09 Lessons',
        'duration': '24h 00m',
        'seats': 'Online + Live Labs',
        'rating': '5.0',
        'reviews': '142',
        'tuition': 'UGX 1,400,000',
        'old_tuition': 'UGX 1,700,000',
        'instructor': 'Grace Namukasa',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_2.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_4.jpg',
        'cover_file': 'courses/course_4.jpg',
        'summary': (
            'Master Chart of Accounts, VAT/WHT tax localizations, Mobile Money & bank reconciliation, '
            'automated inventory valuation, analytic budgets, and audit-ready statements.'
        ),
        'topics': [
            'Configure Chart of Accounts, Journals, Multi-Currency & Fiscal Rules',
            'Automate Customer Invoicing, Mobile Money & Bank Reconciliation',
            'Master Automated Inventory Valuation (AVCO/FIFO) & Cost Centers',
            'Generate Profit & Loss, Balance Sheet, Aged AR/AP & Tax Returns',
        ],
        'sections': [
            (
                'Module 1: Accounting Foundations & Tax Configuration',
                [
                    ('Chart of Accounts, Journals & Fiscal Localization Setup', 2.0, True,
                     '<p>Structure asset, liability, income, and expense accounts with clean reconciliation rules and multi-currency exchange gains/losses.</p>'),
                    ('Configuring VAT, Withholding Tax & Fiscal Positions', 2.0, True,
                     '<p>Automate domestic, exempt, and export tax rules across products and partner categories.</p>'),
                    ('Opening Balances & Trial Balance Cutover Migration', 2.0, False,
                     '<p>Import clean opening AR/AP, bank, and GL balances from legacy accounting tools without double-counting.</p>'),
                ],
            ),
            (
                'Module 2: Receivables, Payables & Bank Reconciliation',
                [
                    ('Customer Invoices, Credit Notes, Payment Terms & Follow-Ups', 2.0, False,
                     '<p>Automate overdue invoice reminders, partial payments, and batch deposit tracking.</p>'),
                    ('Reconciling Bank Statements, Visa Settlements & Mobile Money', 2.5, False,
                     '<p>Import CSV/OFX statements, create reconciliation models for bank fees and mobile-money charges, and match payouts cleanly.</p>'),
                    ('Expense Claims, Petty Cash & Deferred Revenue Schedules', 2.0, False,
                     '<p>Track employee reimbursements and spread annual subscription/tuition revenue across accounting periods.</p>'),
                ],
            ),
            (
                'Module 3: Valuation, Analytics & Financial Statements',
                [
                    ('Anglo-Saxon Real-Time Inventory Valuation (FIFO & AVCO)', 3.0, False,
                     '<p>Understand stock interim accounts, landed costs, and automatic COGS journal entries on delivery.</p>'),
                    ('Analytic Accounts, Cost Centers & Departmental Budgets', 2.5, False,
                     '<p>Monitor project and branch profitability in real time against approved annual budgets.</p>'),
                    ('Period-End Closing, Tax Audit Reports & P&L / Balance Sheet', 3.0, False,
                     '<p>Execute lock dates, audit journal entries, and export board-ready financial statements.</p>'),
                ],
            ),
        ],
    },
    {
        'xmlid': 'channel_course_5',
        'slug': 'odoo-architecture-framework',
        'title': 'Odoo Architecture & Custom Module Framework',
        'track': 'development',
        'track_label': 'Development Track',
        'level': 'Developer Core',
        'modules': '09 Lessons',
        'duration': '20h 45m',
        'seats': 'Online + Code Labs',
        'rating': '4.9',
        'reviews': '115',
        'tuition': 'UGX 1,450,000',
        'old_tuition': 'UGX 1,800,000',
        'instructor': 'David Kato',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_1.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_5.jpg',
        'cover_file': 'courses/course_5.jpg',
        'summary': (
            'Build clean, upgrade-safe Odoo addons from scratch: server architecture, manifests, '
            'XML data loading, XPath view inheritance, search filters, and QWeb PDF reports.'
        ),
        'topics': [
            'Master Odoo modular MVC/MTV architecture, CLI & addons path',
            'Scaffold production addons with __manifest__.py, XML & CSV ACLs',
            'Extend existing Odoo screens & QWeb PDF reports via clean XPath',
            'Capstone Lab: Build & package a custom Sales extension addon online',
        ],
        'sections': [
            (
                'Module 1: Odoo Server Architecture & Dev Environment',
                [
                    ('Odoo Directory Layout, Registry, Workers & CLI Flags', 1.5, True,
                     '<p>Set up an isolated local & cloud developer workspace with PostgreSQL, virtual environments, debugging flags, and hot-reload workflows.</p>'),
                    ('Anatomy of an Odoo Addon: __manifest__.py, Models, Views & Security', 2.0, True,
                     '<p>Scaffold a clean addon using `odoo-bin scaffold` and understand exact file load order and dependencies.</p>'),
                    ('Understanding ir.model.data XMLIDs, noupdate & Data Files', 1.5, False,
                     '<p>Seed master records, sequences, and configuration parameters cleanly across installs and upgrades.</p>'),
                ],
            ),
            (
                'Module 2: UI Views, Menus & XPath Inheritance',
                [
                    ('Form, List, Kanban, Calendar & Search View Architecture', 2.5, False,
                     '<p>Craft clean, responsive Odoo backend interfaces with statusbars, stat buttons, ribbons, and default filters.</p>'),
                    ('Mastering XPath Expressions to Extend Core Odoo Views Safely', 2.5, False,
                     '<p>Inject fields, notebook pages, and action buttons into Sales, CRM, and Accounting without touching core source files.</p>'),
                    ('Securing New Models with ir.model.access.csv & Record Rules', 2.0, False,
                     '<p>Define granular multi-group access policies and verify permissions via multi-user login tests.</p>'),
                ],
            ),
            (
                'Module 3: QWeb Reports & Custom Addon Capstone',
                [
                    ('Designing Custom QWeb PDF Reports & Inherited Invoice Layouts', 2.5, False,
                     '<p>Render crisp multi-page PDF reports with custom paper formats, dynamic totals, and QR codes.</p>'),
                    ('Packaging, Versioning & Code Review Standards', 2.0, False,
                     '<p>Apply OCA-inspired Python & XML linting conventions for clean, maintainable enterprise addons.</p>'),
                    ('Capstone Project: Custom Field Service / Academy Extension Module', 3.0, False,
                     '<p>Ship a complete custom Odoo module from specification to live demo presentation.</p>'),
                ],
            ),
        ],
    },
    {
        'xmlid': 'channel_course_6',
        'slug': 'odoo-models-python-orm',
        'title': 'Odoo Models, Business Logic & Python ORM',
        'track': 'development',
        'track_label': 'Development Track',
        'level': 'Hands-On Code',
        'modules': '09 Lessons',
        'duration': '26h 30m',
        'seats': 'Online + Code Labs',
        'rating': '4.9',
        'reviews': '134',
        'tuition': 'UGX 1,600,000',
        'old_tuition': 'UGX 1,950,000',
        'instructor': 'David Kato',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_1.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_6.jpg',
        'cover_file': 'courses/course_6.jpg',
        'summary': (
            'Design relational models, TransientModel wizards, computed fields, ORM CRUD overrides, '
            'mail.thread mixins, and high-performance PostgreSQL queries with automated tests.'
        ),
        'topics': [
            'Design Model, TransientModel wizards & AbstractModel mixins',
            'Implement Many2one, One2many, Many2many & complex domain filters',
            'Master @api.depends, @api.onchange, @api.constrains & CRUD overrides',
            'Optimize SQL queries, prefetching, Command helpers & unit tests',
        ],
        'sections': [
            (
                'Module 1: Relational Data Modeling & Mixins',
                [
                    ('Model, TransientModel & AbstractModel Inheritance Patterns', 2.5, True,
                     '<p>Learn classical, extension (_inherit), and delegation (_inherits) inheritance plus mail.thread chatter integration.</p>'),
                    ('Relational Fields (Many2one, One2many, Many2many) & Command API', 2.5, True,
                     '<p>Manipulate one2many/many2many relations cleanly with `odoo.fields.Command` and dynamic domain expressions.</p>'),
                    ('Building Interactive TransientModel Wizards & Multi-Record Actions', 2.5, False,
                     '<p>Create batch-processing popups triggered from list view Action menus or smart buttons.</p>'),
                ],
            ),
            (
                'Module 2: Computed Fields, Constraints & ORM Methods',
                [
                    ('Computed Stored vs. Non-Stored Fields & Inverse Methods', 2.5, False,
                     '<p>Write clean `@api.depends` methods across multi-hop relations with proper database indexing.</p>'),
                    ('Validation with @api.constrains, SQL Constraints & @api.onchange', 2.5, False,
                     '<p>Enforce data integrity at both Python ORM and PostgreSQL schema levels.</p>'),
                    ('Overriding create(), write(), unlink() & search_read() Safely', 3.0, False,
                     '<p>Handle batch `vals_list` in `@api.model_create_multi`, prevent recursion loops, and respect `env.su`.</p>'),
                ],
            ),
            (
                'Module 3: Performance, SQL & Automated Testing',
                [
                    ('ORM Prefetching, read_group(), flush() & Avoiding N+1 Queries', 3.0, False,
                     '<p>Profile slow endpoints using `--log-sql` and speed up heavy batch operations 10x.</p>'),
                    ('Using Safe odoo.tools.SQL & Direct PostgreSQL Queries', 2.5, False,
                     '<p>Combine ORM security with parameterized `SQL(...)` wrappers for complex reporting.</p>'),
                    ('Writing TransactionCase Unit Tests & HttpCase Integration Tests', 3.5, False,
                     '<p>Test edge cases, user permissions, and workflow transitions with `odoo-bin --test-tags`.</p>'),
                ],
            ),
        ],
    },
    {
        'xmlid': 'channel_course_7',
        'slug': 'odoo-api-owl-integrations',
        'title': 'Odoo APIs, Owl JS & External Integrations',
        'track': 'development',
        'track_label': 'Development Track',
        'level': 'Advanced Dev',
        'modules': '09 Lessons',
        'duration': '21h 00m',
        'seats': 'Online + Code Labs',
        'rating': '4.8',
        'reviews': '89',
        'tuition': 'UGX 1,650,000',
        'old_tuition': 'UGX 2,000,000',
        'instructor': 'Daniel Mugisha',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_3.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_7.jpg',
        'cover_file': 'courses/course_7.jpg',
        'summary': (
            'Build authenticated REST/JSON endpoints, Mobile Money & Visa payment webhooks, '
            'external XML-RPC/JSON-RPC connectors, and reactive Owl JavaScript components.'
        ),
        'topics': [
            'Build authenticated HTTP controllers, CSRF-safe forms & JSON endpoints',
            'Integrate Mobile Money (MTN/Airtel), Visa webhooks & Tax/EFRIS APIs',
            'Create reactive Owl JS components, field widgets & client actions',
            'Engineer scheduled crons, retry logs & idempotent webhook handlers',
        ],
        'sections': [
            (
                'Module 1: Web Controllers & External RPC Integrations',
                [
                    ('Odoo HTTP Controllers, Routing Auth Modes & JSON Responses', 2.0, True,
                     '<p>Expose public website endpoints, portal views, and Bearer-authenticated REST APIs cleanly.</p>'),
                    ('External System Sync with Python JSON-RPC / XML-RPC Clients', 2.5, True,
                     '<p>Connect e-commerce storefronts, mobile apps, and biometric devices directly to Odoo models.</p>'),
                    ('Securing API Keys, Rate Limits, Signature Verification & Logging', 2.0, False,
                     '<p>Verify HMAC signatures on inbound webhooks and persist immutable audit logs for every payload.</p>'),
                ],
            ),
            (
                'Module 2: Payment & Fiscal Gateway Engineering',
                [
                    ('Building Mobile Money (MTN MoMo & Airtel) & Card Webhook Flows', 3.0, False,
                     '<p>Handle async payment initiation, callback verification, idempotency keys, and auto-reconciled invoices.</p>'),
                    ('Scheduled Cron Jobs (ir.cron) & Background Retry Queues', 2.0, False,
                     '<p>Recover gracefully from third-party network timeouts without duplicating customer charges.</p>'),
                    ('Tax Authority & Logistics Courier API Integration Lab', 2.5, False,
                     '<p>Submit validated invoices to external tax/courier APIs and attach verification QR codes back onto PDFs.</p>'),
                ],
            ),
            (
                'Module 3: Owl JavaScript Framework & Custom Widgets',
                [
                    ('Owl Components, Reactivity (useState), Props & Asset Bundles', 2.5, False,
                     '<p>Understand Odoo JS asset bundles (`web.assets_backend`, `web.assets_frontend`) and reactive templates.</p>'),
                    ('Building Custom Backend Field Widgets & KPI Client Actions', 3.0, False,
                     '<p>Create interactive dashboards and custom widgets registered in `view_widgets` / `fields` registries.</p>'),
                    ('Integration Capstone: End-to-End Mobile Money Checkout Addon', 3.0, False,
                     '<p>Ship a tested payment + Owl status widget integration ready for real-world deployment.</p>'),
                ],
            ),
        ],
    },
    {
        'xmlid': 'channel_course_8',
        'slug': 'deployment-troubleshooting-certification',
        'title': 'Cloud Deployment, Debugging & Odoo Certification',
        'track': 'certification',
        'track_label': 'Certification',
        'level': 'Career Track',
        'modules': '09 Lessons',
        'duration': '16h 00m',
        'seats': 'Online + Mock Exams',
        'rating': '5.0',
        'reviews': '77',
        'tuition': 'UGX 1,200,000',
        'old_tuition': 'UGX 1,500,000',
        'instructor': 'Sarah Nabukenya',
        'instructor_img': '/theme_techthings_academy/static/src/img/instructor_4.jpg?v=4',
        'thumb': '/theme_techthings_academy/static/src/img/courses/course_8.jpg',
        'cover_file': 'courses/course_8.jpg',
        'summary': (
            'Deploy production Odoo securely with PostgreSQL tuning, Nginx SSL, worker sizing, '
            'and log diagnostics, plus timed mock exams for Official Odoo Certification.'
        ),
        'topics': [
            'Deploy production Odoo on Ubuntu/Docker with Nginx Reverse Proxy & SSL',
            'Tune PostgreSQL, size Odoo HTTP/cron workers & automate backups',
            'Diagnose Python tracebacks, QWeb errors & asset bundle bottlenecks',
            'Pass timed Official Odoo Functional & Technical mock exams',
        ],
        'sections': [
            (
                'Module 1: Production Server & Docker Deployment',
                [
                    ('Linux & Docker Compose Production Architecture for Odoo', 1.5, True,
                     '<p>Provision a hardened cloud VPS with systemd/Docker, isolated filestore volumes, and firewall rules.</p>'),
                    ('Nginx Reverse Proxy, HTTPS/SSL, Longpolling & Gevent Workers', 2.0, True,
                     '<p>Route `/websocket` and HTTP workers properly so live chat, POS, and multi-user traffic scale cleanly.</p>'),
                    ('PostgreSQL Memory Tuning & Automated Off-Site Backups', 2.0, False,
                     '<p>Configure automated `pg_dump` + filestore snapshots and run periodic restore drills.</p>'),
                ],
            ),
            (
                'Module 2: Troubleshooting & Performance Diagnostics',
                [
                    ('Reading Odoo Server Logs, Python Tracebacks & QWeb Errors', 2.0, False,
                     '<p>Pinpoint broken XPaths, missing external IDs, and asset compilation issues in seconds.</p>'),
                    ('Database Upgrades, Orphan Cleanup & Module Migration Hygiene', 2.0, False,
                     '<p>Audit installed custom modules and test migrations cleanly in staging clones before production cutover.</p>'),
                    ('Security Hardening: Master Passwords, Rate Limits & Role Audits', 1.5, False,
                     '<p>Lock down `/web/database/manager` endpoints and apply enterprise security checklists.</p>'),
                ],
            ),
            (
                'Module 3: Official Odoo Certification & Career Readiness',
                [
                    ('Functional Certification Timed Mock Exam & Review', 2.0, False,
                     '<p>Practice scenario-based questions covering Accounting, Inventory, Manufacturing, CRM, and Sales.</p>'),
                    ('Technical Certification Mock Exam & Code Audit', 2.0, False,
                     '<p>Test ORM, Security, Views, QWeb, APIs, and Owl architecture under timed exam conditions.</p>'),
                    ('Consulting Portfolio & Freelance / Partner Interview Prep', 1.5, False,
                     '<p>Package your sandbox projects and GitHub addons to win consulting roles in East Africa and remotely.</p>'),
                ],
            ),
        ],
    },
]


def ensure_academy_slide_channels(env):
    """Idempotently create or update the 8 Techthings Odoo Academy eLearning courses (slide.channel)."""
    Channel = env['slide.channel'].sudo()
    Slide = env['slide.slide'].sudo()
    Tag = env['slide.channel.tag'].sudo()
    TagGroup = env['slide.channel.tag.group'].sudo()
    IMD = env['ir.model.data'].sudo()
    website = env['website'].sudo().search([], limit=1)

    tag_group = TagGroup.search([('name', '=', 'Training Track')], limit=1)
    if not tag_group:
        tag_group = TagGroup.create({'name': 'Training Track', 'is_published': True})

    tag_cache = {}
    for label in ['Functional Track', 'Development Track', 'Certification']:
        t = Tag.search([('name', '=', label)], limit=1)
        if not t:
            t = Tag.create({'name': label, 'group_id': tag_group.id})
        tag_cache[label] = t

    created_channels = {}
    for seq_idx, cdata in enumerate(ACADEMY_COURSES, 1):
        img_path = os.path.join(STATIC_IMG_DIR, cdata['cover_file'].replace('/', os.sep))
        img_b64 = False
        if os.path.exists(img_path):
            with open(img_path, 'rb') as f:
                img_b64 = base64.b64encode(f.read()).decode('ascii')

        highlights_li = ''.join(f'<li>{item}</li>' for item in cdata['topics'])
        desc_html = (
            f"<p>{cdata['summary']}</p>"
            f"<h4>What You Will Master Online</h4>"
            f"<ul>{highlights_li}</ul>"
            f"<p><strong>Tuition:</strong> {cdata['tuition']} "
            f"(<em>Early-bird savings from {cdata['old_tuition']}</em>) &bull; "
            f"<strong>Instructor:</strong> {cdata['instructor']} &bull; "
            f"<strong>Accepted Payments:</strong> MTN MoMo, Airtel Money, Visa &amp; Mastercard.</p>"
        )

        vals = {
            'name': cdata['title'],
            'channel_type': 'training',
            'enroll': 'public',
            'visibility': 'public',
            'is_published': True,
            'allow_comment': True,
            'sequence': seq_idx * 10,
            'description': cdata['summary'],
            'description_short': cdata['summary'],
            'description_html': desc_html,
            'tag_ids': [(6, 0, [tag_cache[cdata['track_label']].id])],
        }
        if website:
            vals['website_id'] = website.id
        if img_b64:
            vals['image_1920'] = img_b64

        existing_imd = IMD.search([
            ('module', '=', 'theme_techthings_academy'),
            ('name', '=', cdata['xmlid']),
            ('model', '=', 'slide.channel'),
        ], limit=1)
        channel = Channel.browse(existing_imd.res_id) if existing_imd and existing_imd.res_id else Channel
        if not channel or not channel.exists():
            channel = Channel.search([('name', '=', cdata['title'])], limit=1)
            if channel:
                channel.write(vals)
            else:
                channel = Channel.create(vals)
            if existing_imd:
                existing_imd.write({'res_id': channel.id})
            else:
                IMD.create({
                    'module': 'theme_techthings_academy',
                    'name': cdata['xmlid'],
                    'model': 'slide.channel',
                    'res_id': channel.id,
                    'noupdate': True,
                })
        else:
            channel.write(vals)

        # Ensure structured curriculum sections & lessons exist
        if not channel.slide_ids:
            slide_seq = 10
            for sec_title, lessons in cdata['sections']:
                Slide.create({
                    'name': sec_title,
                    'channel_id': channel.id,
                    'is_category': True,
                    'is_published': True,
                    'sequence': slide_seq,
                })
                slide_seq += 10
                for les_title, les_hours, is_prev, les_html in lessons:
                    Slide.create({
                        'name': les_title,
                        'channel_id': channel.id,
                        'is_category': False,
                        'slide_category': 'article',
                        'is_published': True,
                        'is_preview': is_prev,
                        'completion_time': les_hours,
                        'sequence': slide_seq,
                        'html_content': (
                            f"<div class='p-2'>"
                            f"<h3>{les_title}</h3>"
                            f"{les_html}"
                            f"<p><strong>Online Lab Focus:</strong> Hands-on exercises inside your "
                            f"Techthings Academy Odoo cloud sandbox, guided by {cdata['instructor']}.</p>"
                            f"</div>"
                        ),
                    })
                    slide_seq += 10

        created_channels[cdata['slug']] = channel

    return created_channels


def _html_to_plain(text):
    import re
    return re.sub(r'<[^>]+>', ' ', text or '').strip()


def _format_channel_duration(channel):
    if getattr(channel, 'tt_duration', False):
        return channel.tt_duration
    total_hours = float(getattr(channel, 'total_time', 0.0) or 0.0)
    if total_hours <= 0:
        return 'Self-Paced'
    hrs = int(total_hours)
    mins = int(round((total_hours - hrs) * 60))
    if mins == 60:
        hrs += 1
        mins = 0
    return f"{hrs}h {mins:02d}m"


def _channel_to_course_dict(channel, seed_by_xmlid=None, seed_by_title=None, imd_map=None):
    seed_by_xmlid = seed_by_xmlid or {}
    seed_by_title = seed_by_title or {}
    imd_map = imd_map or {}
    xmlid = imd_map.get(channel.id)
    seed = seed_by_xmlid.get(xmlid) or seed_by_title.get(channel.name) or {}

    sections = channel.tt_section_ids.filtered(lambda s: s.active) if hasattr(channel, 'tt_section_ids') else []
    tracks = [s.slug for s in sections if s.slug]
    if not tracks and seed.get('track'):
        tracks = [seed['track']]

    primary_track = tracks[0] if tracks else 'general'
    track_label = sections[0].name if sections else seed.get('track_label', 'Odoo Academy')

    highlights_raw = (getattr(channel, 'tt_highlights', '') or '').strip()
    if highlights_raw:
        topics = [line.strip() for line in highlights_raw.splitlines() if line.strip()]
    elif seed.get('topics'):
        topics = list(seed['topics'])
    else:
        topics = [s.name for s in channel.slide_ids.filtered(lambda x: not x.is_category and x.is_published)[:4]]

    live_lessons = [
        (s.name, float(s.completion_time or 0.0), bool(s.is_preview), _html_to_plain(getattr(s, 'html_content', '') or ''))
        for s in channel.slide_ids.filtered(lambda x: not x.is_category and x.is_published)
    ]
    sections_list = [('Course Syllabus', live_lessons)] if live_lessons else seed.get('sections', [])

    summary = (getattr(channel, 'tt_summary', '') or '').strip() or _html_to_plain(channel.description) or seed.get('summary', '')
    thumb = seed.get('thumb')
    if not thumb or channel.image_1920:
        thumb = f"/web/image/slide.channel/{channel.id}/image_512"

    rating_val = float(getattr(channel, 'rating_avg', 0.0) or 0.0)
    rating_str = f"{rating_val:.1f}" if rating_val > 0 else (getattr(channel, 'tt_rating_display', '') or seed.get('rating', '5.0'))

    return {
        'channel_id': channel.id,
        'xmlid': xmlid or '',
        'slug': seed.get('slug', f"course-{channel.id}"),
        'title': channel.name,
        'track': primary_track,
        'tracks': tracks,
        'tracks_str': ' '.join(tracks) if tracks else 'all',
        'track_label': track_label,
        'level': getattr(channel, 'tt_level', '') or seed.get('level', 'All Levels'),
        'modules': f"{int(channel.total_slides or len(live_lessons)):02d} Lessons",
        'duration': _format_channel_duration(channel),
        'tuition': getattr(channel, 'tt_tuition', '') or seed.get('tuition', 'Contact Admissions'),
        'old_tuition': getattr(channel, 'tt_old_tuition', '') or seed.get('old_tuition', ''),
        'instructor': getattr(channel, 'tt_instructor_name', '') or (channel.user_id.name if channel.user_id else '') or seed.get('instructor', 'Techthings Mentor'),
        'instructor_img': getattr(channel, 'tt_instructor_img', '') or seed.get('instructor_img', '/theme_techthings_academy/static/src/img/instructor_1.jpg?v=4'),
        'thumb': thumb,
        'summary': summary,
        'topics': topics,
        'rating': rating_str,
        'reviews': str(getattr(channel, 'rating_count', 0) or seed.get('reviews', '0')),
        'course_url': channel.website_url or f'/slides/{channel.id}',
        'slides_count': channel.total_slides or len(live_lessons),
        'sections': sections_list,
    }


def get_academy_courses_with_urls(env, for_homepage=False, for_catalog=False):
    """Return live published slide.channel courses filtered by Academy visibility toggles."""
    Channel = env['slide.channel'].sudo()
    IMD = env['ir.model.data'].sudo()

    seed_by_xmlid = {c['xmlid']: c for c in ACADEMY_COURSES}
    seed_by_title = {c['title']: c for c in ACADEMY_COURSES}

    imds = IMD.search([
        ('module', '=', 'theme_techthings_academy'),
        ('model', '=', 'slide.channel'),
    ])
    imd_map = {rec.res_id: rec.name for rec in imds}

    domain = [('website_published', '=', True)]
    if for_homepage and 'tt_show_on_homepage' in Channel._fields:
        domain.append(('tt_show_on_homepage', '=', True))
    if for_catalog and 'tt_show_in_catalog' in Channel._fields:
        domain.append(('tt_show_in_catalog', '=', True))

    channels = Channel.search(domain, order='sequence asc, id asc')
    return [_channel_to_course_dict(ch, seed_by_xmlid, seed_by_title, imd_map) for ch in channels]


def get_course_meta_for_channel(channel):
    """Look up live Techthings tuition/track metadata for a slide.channel on /slides/<slug>."""
    if not channel:
        return None
    seed_by_xmlid = {c['xmlid']: c for c in ACADEMY_COURSES}
    seed_by_title = {c['title']: c for c in ACADEMY_COURSES}
    IMD = channel.env['ir.model.data'].sudo()
    imd = IMD.search([
        ('module', '=', 'theme_techthings_academy'),
        ('model', '=', 'slide.channel'),
        ('res_id', '=', channel.id),
    ], limit=1)
    imd_map = {channel.id: imd.name} if imd else {}
    return _channel_to_course_dict(channel.sudo(), seed_by_xmlid, seed_by_title, imd_map)


def _course_matches_query(course, q_lower):
    """Return the first matching lesson title (if matched via curriculum) or True/False."""
    if not q_lower:
        return ''
    if (
        q_lower in course['title'].lower()
        or q_lower in course['summary'].lower()
        or q_lower in course['track_label'].lower()
        or q_lower in course['instructor'].lower()
        or any(q_lower in t.lower() for t in course['topics'])
    ):
        for sec_title, lessons in course.get('sections', []):
            for les_title, _hrs, _prev, _html in lessons:
                if q_lower in les_title.lower():
                    return les_title
        return True
    for sec_title, lessons in course.get('sections', []):
        if q_lower in sec_title.lower():
            return sec_title
        for les_title, _hrs, _prev, les_html in lessons:
            if q_lower in les_title.lower() or q_lower in les_html.lower():
                return les_title
    return False


class TechthingsAcademyController(http.Controller):

    @http.route(['/courses'], type='http', auth='public', website=True, sitemap=True)
    def academy_courses(self, track='all', q='', **kwargs):
        track_clean = (track or 'all').strip().lower()
        query_clean = (q or '').strip()
        filtered = get_academy_courses_with_urls(request.env, for_catalog=True)
        if track_clean and track_clean != 'all':
            filtered = [c for c in filtered if track_clean in c.get('tracks', [])]
        if query_clean:
            q_lower = query_clean.lower()
            filtered = [c for c in filtered if _course_matches_query(c, q_lower)]
        return request.render('theme_techthings_academy.courses_page', {
            'courses': filtered,
            'sections': request.website._get_academy_sections() if hasattr(request, 'website') else [],
            'active_track': track_clean,
            'search_query': query_clean,
            'total_count': len(filtered),
        })

    @http.route(['/academy/search'], type='http', auth='public', website=True, methods=['GET'])
    def academy_live_search(self, track='all', q='', **kwargs):
        """Return JSON matches across courses and eLearning lessons for the header search bar."""
        track_clean = (track or 'all').strip().lower()
        query_clean = (q or '').strip()
        q_lower = query_clean.lower()
        courses = get_academy_courses_with_urls(request.env, for_catalog=True)
        if track_clean and track_clean != 'all':
            courses = [c for c in courses if track_clean in c.get('tracks', [])]

        results = []
        for c in courses:
            match = _course_matches_query(c, q_lower)
            if query_clean and not match:
                continue
            results.append({
                'title': c['title'],
                'track': c['track'],
                'track_label': c['track_label'],
                'tuition': c['tuition'],
                'duration': c['duration'],
                'modules': c['modules'],
                'url': c['course_url'],
                'matched_lesson': match if isinstance(match, str) and match else '',
            })

        params = {}
        if track_clean and track_clean != 'all':
            params['track'] = track_clean
        if query_clean:
            params['q'] = query_clean
        view_all_url = '/courses' + (f"?{urlencode(params)}" if params else '')
        return request.make_json_response({
            'ok': True,
            'count': len(results),
            'results': results[:8],
            'view_all_url': view_all_url,
        })

    @http.route(['/about'], type='http', auth='public', website=True, sitemap=True)
    def academy_about(self, **kwargs):
        return request.render('theme_techthings_academy.about_page', {
            'courses': get_academy_courses_with_urls(request.env),
        })

    @http.route(['/contactus'], type='http', auth='public', website=True, sitemap=True, methods=['GET', 'POST'])
    def academy_contactus(self, **post):
        submitted = False
        error_msg = ''
        ref_code = ''

        if request.httprequest.method == 'POST':
            full_name = (post.get('full_name') or '').strip()
            email = (post.get('email') or '').strip()
            phone = (post.get('phone') or '').strip()
            topic = (post.get('topic') or 'admissions').strip()
            subject = (post.get('subject') or '').strip()
            message = (post.get('message') or '').strip()

            if not full_name or not email or not message:
                error_msg = 'Please enter your name, email address, and message so our team can assist you.'
            else:
                ref_code = f"TTQ-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
                try:
                    Partner = request.env['res.partner'].sudo()
                    partner = Partner.search([('email', '=', email)], limit=1)
                    note_html = (
                        f"<p><strong>Techthings Odoo Academy Contact Inquiry ({ref_code})</strong><br/>"
                        f"Topic: {topic}<br/>Subject: {subject or '-'}<br/>"
                        f"Message: {message}</p>"
                    )
                    if partner:
                        partner.write({
                            'phone': partner.phone or phone,
                            'comment': (partner.comment or '') + note_html,
                        })
                    else:
                        Partner.create({
                            'name': full_name,
                            'email': email,
                            'phone': phone or False,
                            'comment': note_html,
                        })

                    ICP = request.env['ir.config_parameter'].sudo()
                    raw = ICP.get_param('techthings_academy.contact_inquiries', '[]')
                    try:
                        inquiries = json.loads(raw)
                    except Exception:
                        inquiries = []
                    inquiries.append({
                        'ref': ref_code,
                        'full_name': full_name,
                        'email': email,
                        'phone': phone,
                        'topic': topic,
                        'subject': subject,
                        'message': message,
                        'created_at': datetime.utcnow().isoformat(),
                    })
                    ICP.set_param('techthings_academy.contact_inquiries', json.dumps(inquiries[-100:]))
                except Exception as exc:
                    _logger.warning("Failed persisting contact inquiry: %s", exc)
                submitted = True

        return request.render('theme_techthings_academy.contact_page', {
            'submitted': submitted,
            'error_msg': error_msg,
            'ref_code': ref_code,
            'form_data': post if request.httprequest.method == 'POST' else {},
        })

    @http.route(['/register'], type='http', auth='public', website=True, sitemap=True, methods=['GET', 'POST'])
    def academy_register(self, **post):
        submitted = False
        error_msg = ''
        ref_code = ''
        selected_track = post.get('track', 'functional')
        selected_course = post.get('course', '')
        selected_payment = post.get('payment_method', 'mobile_money_mtn')
        courses = get_academy_courses_with_urls(request.env)

        if not selected_course and post.get('course_id'):
            try:
                cid = int(post.get('course_id'))
                for c in courses:
                    if c.get('channel_id') == cid:
                        selected_course = c['slug']
                        selected_track = c['track']
                        break
            except Exception:
                pass

        if request.httprequest.method == 'POST':
            full_name = (post.get('full_name') or '').strip()
            email = (post.get('email') or '').strip()
            phone = (post.get('phone') or '').strip()
            track = (post.get('track') or 'functional').strip()
            course = (post.get('course') or '').strip()
            experience = (post.get('experience_level') or 'beginner').strip()
            learning_mode = (post.get('learning_mode') or 'online').strip()
            payment_method = (post.get('payment_method') or 'mobile_money_mtn').strip()
            notes = (post.get('notes') or '').strip()

            if not full_name or not email or not phone:
                error_msg = 'Please provide your full name, email address, and phone number to complete enrollment.'
            else:
                ref_code = f"TTA-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"
                try:
                    Partner = request.env['res.partner'].sudo()
                    partner = Partner.search([('email', '=', email)], limit=1)
                    note_html = (
                        f"<p><strong>Techthings Odoo Academy Enrollment ({ref_code})</strong><br/>"
                        f"Track: {track}<br/>Course: {course or 'Full Track Bundle'}<br/>"
                        f"Experience: {experience} | Format: {learning_mode}<br/>"
                        f"Payment Method: {payment_method}<br/>"
                        f"Notes: {notes or '-'}</p>"
                    )
                    if partner:
                        partner.write({
                            'phone': partner.phone or phone,
                            'comment': (partner.comment or '') + note_html,
                        })
                    else:
                        Partner.create({
                            'name': full_name,
                            'email': email,
                            'phone': phone,
                            'comment': note_html,
                        })

                    ICP = request.env['ir.config_parameter'].sudo()
                    existing_raw = ICP.get_param('techthings_academy.registrations', '[]')
                    try:
                        records = json.loads(existing_raw)
                    except Exception:
                        records = []
                    records.append({
                        'ref': ref_code,
                        'full_name': full_name,
                        'email': email,
                        'phone': phone,
                        'track': track,
                        'course': course,
                        'experience': experience,
                        'learning_mode': learning_mode,
                        'payment_method': payment_method,
                        'created_at': datetime.utcnow().isoformat(),
                    })
                    ICP.set_param('techthings_academy.registrations', json.dumps(records[-100:]))
                except Exception as exc:
                    _logger.warning("Failed persisting enrollment in partner/ICP: %s", exc)
                submitted = True

        return request.render('theme_techthings_academy.register_page', {
            'submitted': submitted,
            'error_msg': error_msg,
            'ref_code': ref_code,
            'selected_track': selected_track,
            'selected_course': selected_course,
            'selected_payment': selected_payment,
            'courses': courses,
            'form_data': post if request.httprequest.method == 'POST' else {},
        })

    @http.route(['/academy/newsletter'], type='http', auth='public', website=True, methods=['POST'])
    def academy_newsletter(self, **post):
        email = (post.get('email') or '').strip()
        if not email or '@' not in email:
            return request.make_json_response({'ok': False, 'message': 'Please enter a valid email address.'}, status=400)
        try:
            ICP = request.env['ir.config_parameter'].sudo()
            raw = ICP.get_param('techthings_academy.newsletter_emails', '[]')
            emails = json.loads(raw) if raw else []
            if email not in emails:
                emails.append(email)
                ICP.set_param('techthings_academy.newsletter_emails', json.dumps(emails[-500:]))
        except Exception as exc:
            _logger.warning("Newsletter save error: %s", exc)
        return request.make_json_response({
            'ok': True,
            'message': f'Subscribed {email}! You will receive upcoming Techthings Odoo Academy cohort alerts.',
        })

    def _vault_csp_frame_ancestors(self, allowed_domains):
        ancestors = ["'self'"]
        for dom in allowed_domains or []:
            clean = dom.lstrip('*').lstrip('.') if dom.startswith('*.') else dom
            prefix = '*.' if dom.startswith('*.') else ''
            ancestors.append(f"https://{prefix}{clean}")
            ancestors.append(f"http://{prefix}{clean}")
        return " ".join(dict.fromkeys(ancestors))

    def _vault_forbidden_response(self, title, message, is_html=True):
        if not is_html:
            return request.make_response(message, headers=[
                ('Content-Type', 'text/plain; charset=utf-8'),
                ('Cache-Control', 'no-store'),
            ], status=403)
        html_body = request.env['ir.qweb']._render('theme_techthings_academy.protected_video_blocked', {
            'block_title': title,
            'block_message': message,
        })
        return request.make_response(html_body, headers=[
            ('Content-Type', 'text/html; charset=utf-8'),
            ('Cache-Control', 'no-store'),
            ('X-Content-Type-Options', 'nosniff'),
        ], status=403)

    def _log_vault_access(self, slide_sudo, status, request_host, referer, origin, remote_ip, reason=''):
        try:
            website = slide_sudo.channel_id.website_id or request.env['website'].sudo().search([], limit=1)
            if website and not website.tt_domain_logging_enabled:
                return
            request.env['academy.video.access.log'].sudo().create({
                'slide_id': slide_sudo.id if slide_sudo and slide_sudo.exists() else False,
                'user_id': request.env.user.id if request.env.user else False,
                'status': status,
                'request_host': request_host or '',
                'referer': (referer or '')[:500],
                'origin': (origin or '')[:255],
                'remote_ip': remote_ip or '',
                'reason': (reason or '')[:255],
            })
        except Exception as exc:
            _logger.debug("Vault access log skipped: %s", exc)

    @http.route(['/academy/video/player/<int:slide_id>'], type='http', auth='public', website=True, sitemap=False)
    def academy_protected_video_player(self, slide_id, **kwargs):
        slide = request.env['slide.slide'].browse(slide_id)
        slide_sudo = slide.sudo()
        if not slide_sudo.exists() or not slide_sudo.active or slide_sudo.video_source_type != 'techthings_vault':
            return request.not_found()

        headers = request.httprequest.headers
        host = request.httprequest.host
        referer = headers.get('Referer')
        origin = headers.get('Origin')
        remote_ip = request.httprequest.remote_addr
        sec_fetch_site = (headers.get('Sec-Fetch-Site') or '').lower()
        domain_lock_active = slide_sudo._is_vault_domain_lock_active()

        if domain_lock_active and (
            sec_fetch_site == 'cross-site'
            or not slide_sudo._is_vault_origin_allowed(request_host=host, referer=referer, origin=origin)
        ):
            self._log_vault_access(
                slide_sudo, 'blocked_domain', host, referer, origin, remote_ip,
                reason=f"Denied player domain/referer (sec-fetch-site={sec_fetch_site or 'none'})",
            )
            return self._vault_forbidden_response(
                'Domain Locked',
                'Playback denied: this Techthings Odoo Academy video is restricted to authorized academy domains only.',
            )

        has_access = bool(
            slide_sudo.website_published and (
                slide_sudo.is_preview
                or slide.channel_id.is_member
                or slide.channel_id.can_upload
            )
        )
        if not has_access and slide.channel_id.can_upload:
            has_access = True
        if not has_access:
            self._log_vault_access(
                slide_sudo, 'blocked_access', host, referer, origin, remote_ip,
                reason='Viewer is not enrolled and lesson is not a preview',
            )
            return self._vault_forbidden_response(
                'Enrollment Required',
                'Please enroll and sign in with your student account to unlock this protected video lesson.',
            )

        self._log_vault_access(
            slide_sudo, 'allowed', host, referer, origin, remote_ip,
            reason='Player authorized and stream token issued',
        )

        token = slide_sudo._generate_vault_token(
            user_id=request.env.user.id,
            host=host,
            ttl_seconds=7200,
        )
        user = request.env.user
        is_public = user._is_public()
        viewer_label = (
            f"Preview Guest · {_strip_port(_normalize_host_entry(host))}"
            if is_public
            else f"{user.email or user.name} · {_strip_port(_normalize_host_entry(host))}"
        )
        show_watermark = bool(
            slide_sudo.tt_watermark_enabled
            and (slide_sudo.channel_id.tt_video_watermark_enabled is not False)
        )
        allowed_domains = slide_sudo._get_vault_allowed_domains(request_host=host)
        frame_ancestors = self._vault_csp_frame_ancestors(allowed_domains) if domain_lock_active else '*'
        stream_url = f"/academy/video/stream/{slide_sudo.id}?token={token}"

        html_body = request.env['ir.qweb']._render('theme_techthings_academy.protected_video_player', {
            'slide': slide_sudo,
            'stream_url': stream_url,
            'viewer_label': viewer_label,
            'show_watermark': show_watermark,
            'disable_download': bool(slide_sudo.tt_disable_download),
            'slide_completed': bool(slide.user_has_completed) if not is_public else False,
            'is_member': bool(slide.channel_id.is_member) if not is_public else False,
        })
        resp_headers = [
            ('Content-Type', 'text/html; charset=utf-8'),
            ('Content-Security-Policy', (
                f"default-src 'self' 'unsafe-inline'; "
                f"media-src 'self' blob:; "
                f"img-src 'self' data:; "
                f"frame-ancestors {frame_ancestors};"
            )),
            ('X-Content-Type-Options', 'nosniff'),
            ('Referrer-Policy', 'strict-origin-when-cross-origin'),
            ('Cache-Control', 'private, no-store, no-cache, must-revalidate'),
        ]
        if domain_lock_active:
            resp_headers.append(('X-Frame-Options', 'SAMEORIGIN'))
        return request.make_response(html_body, headers=resp_headers)

    @http.route(['/academy/video/stream/<int:slide_id>'], type='http', auth='public', website=True, sitemap=False)
    def academy_protected_video_stream(self, slide_id, token=None, **kwargs):
        slide = request.env['slide.slide'].browse(slide_id)
        slide_sudo = slide.sudo()
        if not slide_sudo.exists() or not slide_sudo.active or slide_sudo.video_source_type != 'techthings_vault':
            return request.not_found()

        headers = request.httprequest.headers
        host = request.httprequest.host
        referer = headers.get('Referer')
        origin = headers.get('Origin')
        remote_ip = request.httprequest.remote_addr
        sec_fetch_site = (headers.get('Sec-Fetch-Site') or '').lower()
        sec_fetch_dest = (headers.get('Sec-Fetch-Dest') or '').lower()
        domain_lock_active = slide_sudo._is_vault_domain_lock_active()

        # Block direct top-level browser tab navigation / hotlink scraping
        if sec_fetch_dest == 'document' or (domain_lock_active and sec_fetch_site == 'cross-site'):
            self._log_vault_access(
                slide_sudo, 'blocked_hotlink', host, referer, origin, remote_ip,
                reason=f"Blocked stream request (sec-fetch-dest={sec_fetch_dest}, sec-fetch-site={sec_fetch_site})",
            )
            return self._vault_forbidden_response('Forbidden', 'Direct download or cross-site hotlinking is blocked.', is_html=False)

        if not referer and sec_fetch_site != 'same-origin':
            self._log_vault_access(
                slide_sudo, 'blocked_hotlink', host, referer, origin, remote_ip,
                reason='Missing authorized player origin/referer',
            )
            return self._vault_forbidden_response('Forbidden', 'Missing authorized player origin.', is_html=False)

        if domain_lock_active and not slide_sudo._is_vault_origin_allowed(request_host=host, referer=referer, origin=origin):
            self._log_vault_access(
                slide_sudo, 'blocked_domain', host, referer, origin, remote_ip,
                reason='Unauthorized domain/referer on stream endpoint',
            )
            return self._vault_forbidden_response('Forbidden', 'Unauthorized playback domain.', is_html=False)

        if not slide_sudo._verify_vault_token(token, request.env.user.id, host):
            self._log_vault_access(
                slide_sudo, 'blocked_token', host, referer, origin, remote_ip,
                reason='Invalid or expired video stream token',
            )
            return self._vault_forbidden_response('Forbidden', 'Invalid or expired video stream token.', is_html=False)

        has_access = bool(
            (slide_sudo.website_published and (slide_sudo.is_preview or slide.channel_id.is_member))
            or slide.channel_id.can_upload
        )
        if not has_access:
            self._log_vault_access(
                slide_sudo, 'blocked_access', host, referer, origin, remote_ip,
                reason='Course enrollment required for stream',
            )
            return self._vault_forbidden_response('Forbidden', 'Course enrollment required.', is_html=False)

        Attachment = request.env['ir.attachment'].sudo()
        att = Attachment.search([
            ('res_model', '=', 'slide.slide'),
            ('res_id', '=', slide_sudo.id),
            ('res_field', '=', 'tt_video_file'),
        ], limit=1)

        file_path = att._full_path(att.store_fname) if att and att.store_fname else None
        raw_bytes = None
        if file_path and os.path.isfile(file_path):
            total_size = os.path.getsize(file_path)
            filename = att.name or slide_sudo.tt_video_filename or f'lesson_{slide_sudo.id}.mp4'
        elif att and att.raw:
            raw_bytes = bytes(att.raw.content) if hasattr(att.raw, 'content') else bytes(att.raw)
            total_size = len(raw_bytes)
            filename = att.name or slide_sudo.tt_video_filename or f'lesson_{slide_sudo.id}.mp4'
            file_path = None
        elif slide_sudo.tt_video_file:
            val = slide_sudo.tt_video_file
            raw_bytes = bytes(val.content) if hasattr(val, 'content') else (base64.b64decode(val) if isinstance(val, str) else bytes(val))
            total_size = len(raw_bytes)
            filename = slide_sudo.tt_video_filename or f'lesson_{slide_sudo.id}.mp4'
            file_path = None
        else:
            try:
                with file_open('theme_techthings_academy/static/src/media/sample_odoo_lesson.mp4', 'rb') as f:
                    raw_bytes = f.read()
                total_size = len(raw_bytes)
                filename = 'sample_odoo_lesson.mp4'
                file_path = None
            except OSError:
                return request.not_found()

        mime_type = mimetypes.guess_type(filename)[0] or (att.mimetype if att else None) or 'video/mp4'
        if mime_type == 'application/octet-stream':
            mime_type = 'video/mp4'

        range_header = headers.get('Range')
        start = 0
        end = max(0, total_size - 1)
        status_code = 200
        if range_header and total_size > 0:
            match = re.match(r'bytes=(\d*)-(\d*)', range_header.strip())
            if match:
                start_str, end_str = match.groups()
                if start_str:
                    start = int(start_str)
                elif end_str:
                    start = max(0, total_size - int(end_str))
                if end_str and start_str:
                    end = min(int(end_str), total_size - 1)
                if start >= total_size or start > end:
                    return request.make_response('', headers=[
                        ('Content-Range', f'bytes */{total_size}'),
                    ], status=416)
                status_code = 206

        length = (end - start + 1) if total_size > 0 else 0

        if file_path:
            def _iter_file_range():
                chunk_size = 262144  # 256 KB chunks
                with open(file_path, 'rb') as fh:
                    fh.seek(start)
                    remaining = length
                    while remaining > 0:
                        data = fh.read(min(chunk_size, remaining))
                        if not data:
                            break
                        remaining -= len(data)
                        yield data

            payload = _iter_file_range()
        else:
            payload = raw_bytes[start:end + 1] if total_size > 0 else b''

        resp_headers = [
            ('Content-Type', mime_type),
            ('Accept-Ranges', 'bytes'),
            ('Content-Length', str(length)),
            ('Content-Disposition', f'inline; filename="{os.path.basename(filename)}"'),
            ('Cache-Control', 'private, no-store, no-cache, must-revalidate'),
            ('X-Content-Type-Options', 'nosniff'),
            ('Cross-Origin-Resource-Policy', 'same-origin'),
        ]
        if status_code == 206:
            resp_headers.append(('Content-Range', f'bytes {start}-{end}/{total_size}'))

        return request.make_response(payload, headers=resp_headers, status=status_code)
