"""The admin panel's Developer guide (user request 2026-12-15): every step for running Deskanion ERP —
servers, releases, backups, restore practice, the admin panel, the laptop — in one place, with examples.

Chapters are Markdown files in erp_control/developer_guide/ (engine: erp_core/guide.py). They replaced
docs/DEPLOYMENT-GUIDE.md and the loose checklists; "guide part K" etc. still means the chapter with that
letter. Only System Manager (the platform owner) may open it; it holds no passwords or keys, ever.
"""

import os

import frappe

from erp_core import guide

FOLDER = os.path.join(os.path.dirname(__file__), "developer_guide")


@frappe.whitelist()
def get_guide():
    frappe.only_for("System Manager")
    return guide.chapters(FOLDER)
