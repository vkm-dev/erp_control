"""Sent to the browser at sign-in (2026-12-23): plain feature names for panel screens (public/js/panel_words.js)."""


def boot_session(bootinfo):
    from erp_control import rules

    bootinfo.erp_panel_features = {key: spec[0] for key, spec in rules.FEATURES.items()}
