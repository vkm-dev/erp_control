"""Makes a new shop site with `bench new-site`, without putting passwords on a command line
(audit 2026-11-27). Anyone on the server can read a process's command line (`ps`), so the database
root password and the new Administrator password come in the environment, never in argv:

    ERP_DB_ROOT_PASSWORD=… ERP_ADMIN_PASSWORD=… env/bin/python -m erp_control.site_maker SITE APP [APP…]

Frappe's own site installer runs inside this process with the same options the panel used before.

A failed install is undone (site folder, database and database user removed). `bench new-site`
undoes a failure only after asking at a keyboard, and the panel has none: a half-made site was left
behind, and Create then refused it for ever as "not made by this panel" (audit 2026-11-27).
"""

import json
import os
import sys
import traceback


def ensure_encryption_key(site):
    """Give the site its encryption key at once. Frappe makes it only on the first encrypted value; on a
    server the web process and a worker can then each make a DIFFERENT key at the same moment, and a
    saved password becomes unreadable ("Failed to decrypt key", staging 2026-11-29). Never replaces a key."""
    path = os.path.join(site, "site_config.json")
    with open(path) as stream:
        if json.load(stream).get("encryption_key"):
            return False
    from cryptography.fernet import Fernet
    from frappe.installer import update_site_config
    update_site_config("encryption_key", Fernet.generate_key().decode(), site_config_path=path)
    return True


def mark(site, slug):
    """The panel's marker, written in the same step that makes the site (audit 2027-01-02, D-12): marked only
    afterwards, a stop in between left a site every retry refused as "not made by this panel". A failure here
    undoes the site like any other."""
    if not slug:
        return
    from frappe.installer import update_site_config

    from erp_control.shop_runner import MARKER
    update_site_config(MARKER, slug, site_config_path=os.path.join(site, "site_config.json"))


def main(site, apps):
    root, admin = os.environ.get("ERP_DB_ROOT_PASSWORD"), os.environ.get("ERP_ADMIN_PASSWORD")
    if not root or not admin:
        raise SystemExit("The database root password and the Administrator password must be in the environment.")
    bench = os.environ.get("ERP_BENCH") or os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    os.chdir(os.path.join(bench, "sites"))  # where `bench` runs every site command
    if os.path.exists(site):
        # Never undo (delete) a site this run did not make.
        raise SystemExit(f"Site {site} already exists; nothing was changed.")
    import frappe
    from frappe.installer import _new_site
    from frappe.utils import CallbackManager

    frappe.init(site, new_site=True)
    undo = CallbackManager()  # filled by Frappe as it makes the folder, then the database and user
    try:
        _new_site(None, site, db_root_password=root, admin_password=admin, install_apps=list(apps),
                  db_type="mariadb", rollback_callback=undo, mariadb_user_host_login_scope="%")
        ensure_encryption_key(site)
        mark(site, os.environ.get("ERP_TENANT_SLUG"))
    except BaseException:  # also SystemExit from inside the installer
        traceback.print_exc()
        try:
            undo.run()
            print(f"Site creation failed; {site} was removed again, so Create can simply be asked again.")
        except Exception:
            traceback.print_exc()
            print(f"Site creation failed and {site} could not be removed: remove it by hand before trying again.")
        raise SystemExit(1)
    finally:
        frappe.destroy()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
