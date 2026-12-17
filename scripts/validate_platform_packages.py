#!/usr/bin/env python3
"""Fail if a reference Marketplace package violates the metadata contract.

Prefer the platform package validator from
`qefro-platform` branch `cursor/package-validator-guards-6578`:

    cargo build -p solution-service --example validate_package
    python3 scripts/validate_platform_packages.py

Set PLATFORM_PACKAGE_VALIDATOR to that example binary. When the binary is
absent, this script still enforces the contract rules below and prints
`platform binary did not run`.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.stderr.write("PyYAML is required. pip install pyyaml\n")
    raise SystemExit(1)

ROOT = Path(__file__).resolve().parents[1]
APPS = ROOT / "apps"

# Grown as each reference package is added and validated.
REFERENCE_APPS = (
    "clinic-pro",
    "coworking",
    "inventory-orders",
    "gym",
)

FIELD_TYPES = {
    "string",
    "integer",
    "float",
    "boolean",
    "date",
    "datetime",
    "email",
    "phone",
    "url",
    "uuid",
    "enum",
    "json",
    "person",
    "relation",
    "image",
    "media",
}
STEP_TYPES = {
    "ask",
    "tool",
    "condition",
    "challenge",
    "upload",
    "delay",
    "approval",
    "message",
    "tag",
    "assign",
    "activity",
    "complete",
}
ENTITY_OPS = {
    "create",
    "list",
    "get",
    "update",
    "delete",
    "restore",
    "availability",
    "aggregate",
    "insert",
    "find",
    "cancel",
    "dates",
    "slots",
}
CAPABILITIES = {
    "theme.get",
    "user.get",
    "tenant.get",
    "workflow.trigger",
    "connector.invoke",
    "runtime.query",
    "customer.query",
    "storage.read",
    "storage.write",
    "storage.update",
    "storage.delete",
    "marketing.read",
    "marketing.write",
    "organization.read",
    "organization.write",
    "organization.task.execute",
    "runtime.read",
    "workflow.execute",
    "customer.read",
}
WIDGET_KINDS = {
    "metric",
    "table",
    "chart",
    "kanban",
    "calendar",
    "status",
    "map",
    "timeline",
    "activity",
    "markdown",
    "form",
    "booking_link",
    "cart_checkout",
}
ICONS = {
    "home",
    "calendar",
    "chef-hat",
    "receipt",
    "users",
    "user",
    "file-text",
    "bar-chart",
    "settings",
    "package",
    "clipboard",
    "credit-card",
    "activity",
    "list",
    "clock",
    "map",
    "stethoscope",
    "wallet",
    "report",
    "workflow",
}
FORM_TYPES = {"text", "textarea", "number", "date", "time", "select", "image", "media"}
HOST_PAGES = {"contacts", "automations", "roles"}
TRIGGERS = {"conversation", "event", "schedule", "webhook"}
MANIFEST_SETTING_TYPES = {"string", "number", "boolean", "color", "url"}


def load_yaml(path: Path):
    text = path.read_text(encoding="utf-8")
    if "!!" in text:
        raise ValueError(f"{path}: YAML tags are not allowed")
    return yaml.safe_load(text)


def binary_candidates() -> list[Path]:
    found = []
    env = os.environ.get("PLATFORM_PACKAGE_VALIDATOR", "").strip()
    if env:
        found.append(Path(env))
    found.extend(
        [
            Path("/tmp/qefro-platform-validator/target/debug/examples/validate_package"),
            Path("/tmp/qefro-platform-validator/target/release/examples/validate_package"),
        ]
    )
    return [path for path in found if path.is_file()]


def walk_steps(flow: dict):
    return [step for step in flow.get("steps") or [] if isinstance(step, dict)]


def validate_app(app_id: str) -> list[str]:
    errors: list[str] = []
    app = APPS / app_id
    manifest_path = app / "manifest.yaml"
    if not manifest_path.is_file():
        return [f"{app_id}: missing manifest.yaml"]
    try:
        manifest = load_yaml(manifest_path)
    except Exception as exc:  # noqa: BLE001 - report and continue
        return [f"{app_id}: {exc}"]
    if not isinstance(manifest, dict):
        return [f"{app_id}: manifest is not a mapping"]

    def err(message: str) -> None:
        errors.append(f"{app_id}: {message}")

    if manifest.get("id") != app_id:
        err(f"manifest id is {manifest.get('id')!r}")
    if manifest.get("hosting") != "runtime":
        err("hosting must be runtime")
    if manifest.get("agent") or manifest.get("goal"):
        err("agent and goal blocks are not declared on reference packages")
    if manifest.get("endpoint"):
        err("runtime packages must not declare an endpoint")

    entity_ids = list(manifest.get("entities") or [])
    flow_ids = list(manifest.get("flows") or [])
    entity_files = sorted(p.stem for p in (app / "entities").glob("*.yaml"))
    flow_files = sorted(p.stem for p in (app / "workflows").glob("*.yaml"))
    if sorted(entity_ids) != entity_files:
        err(f"entities do not match files: {sorted(entity_ids)} != {entity_files}")
    if sorted(flow_ids) != flow_files:
        err(f"flows do not match files: {sorted(flow_ids)} != {flow_files}")

    events = set(manifest.get("events") or [])
    for event in events:
        if "." not in str(event):
            err(f"event {event} is not namespaced")

    for perm in manifest.get("permissions") or []:
        parts = str(perm).split(".")
        if len(parts) != 2 or not parts[0] or not parts[1]:
            err(f"permission {perm} is not resource.action")
    for cap in manifest.get("capabilities") or []:
        if cap not in CAPABILITIES:
            err(f"unknown capability {cap}")

    schema_keys = set()
    settings_path = app / "settings" / "business.yaml"
    if settings_path.is_file():
        try:
            schema = load_yaml(settings_path) or {}
        except Exception as exc:  # noqa: BLE001
            err(str(exc))
            schema = {}
        schema_keys = set((schema.get("settings") or {}) if isinstance(schema, dict) else {})
    for spec in manifest.get("settings") or []:
        if isinstance(spec, str):
            key, spec_type = spec, "string"
        else:
            key = spec.get("key")
            spec_type = spec.get("type", "string")
        if spec_type not in MANIFEST_SETTING_TYPES:
            err(f"setting {key} type {spec_type} is outside the manifest allowlist")
        if key not in schema_keys:
            err(f"setting {key} is not in settings/business.yaml")

    entities = {}
    for path in sorted((app / "entities").glob("*.yaml")):
        try:
            entity = load_yaml(path)
        except Exception as exc:  # noqa: BLE001
            err(str(exc))
            continue
        if not isinstance(entity, dict):
            err(f"{path.name} is not a mapping")
            continue
        if entity.get("id") != path.stem:
            err(f"{path.name} id is {entity.get('id')!r}")
        entities[path.stem] = entity
        fields = entity.get("fields") or []
        if not isinstance(fields, list) or not fields:
            err(f"{path.stem} needs a field list")
            continue
        names = []
        person_count = 0
        for field in fields:
            if not isinstance(field, dict):
                err(f"{path.stem} has a non-object field")
                continue
            names.append(field.get("name"))
            ftype = field.get("type")
            if ftype not in FIELD_TYPES:
                err(f"{path.stem}.{field.get('name')} type {ftype} is not canonical")
            lowered = str(field.get("name") or "").lower()
            if lowered in {"workspace_id", "tenant_id", "installation_id", "organization_id"}:
                err(f"{path.stem} declares authority field {lowered}")
            if ftype == "enum" and not field.get("enum_values"):
                err(f"{path.stem}.{field.get('name')} enum has no values")
            if ftype == "relation" and not field.get("ref_entity"):
                err(f"{path.stem}.{field.get('name')} relation needs ref_entity")
            if ftype == "person":
                person_count += 1
                if field.get("ref_entity", "person") != "person":
                    err(f"{path.stem}.{field.get('name')} person ref must be person")
            if field.get("unique") and ftype in {"person", "relation", "image", "media", "json"}:
                err(f"{path.stem}.{field.get('name')} cannot be unique")
        if len(names) != len(set(names)):
            err(f"{path.stem} has duplicate fields")
        if person_count > 1:
            err(f"{path.stem} has more than one person field")
        if entity.get("scope") == "customer" and person_count != 1:
            err(f"{path.stem} scope customer needs exactly one person field")
        availability = entity.get("availability") or {}
        mode = ((availability.get("capacity") or {}).get("mode"))
        if mode == "limited":
            err(f"{path.stem} uses capacity mode limited, which the runtime rejects")
        for event in (entity.get("status_events") or {}).values():
            if event not in events:
                err(f"{path.stem} status event {event} is not on the manifest")
        for spec in entity.get("date_events") or []:
            if spec.get("event") not in events:
                err(f"{path.stem} date event {spec.get('event')} is not on the manifest")

    for entity in entities.values():
        for field in entity.get("fields") or []:
            if field.get("type") == "relation":
                ref = field.get("ref_entity")
                if ref not in entities and ref != "person":
                    err(f"{entity.get('id')}.{field.get('name')} refs missing {ref}")

    for path in sorted((app / "workflows").glob("*.yaml")):
        try:
            flow = load_yaml(path)
        except Exception as exc:  # noqa: BLE001
            err(str(exc))
            continue
        if not isinstance(flow, dict):
            err(f"{path.name} is not a mapping")
            continue
        if flow.get("id") != path.stem:
            err(f"{path.name} id is {flow.get('id')!r}")
        trigger = flow.get("trigger") or {}
        if trigger.get("type") not in TRIGGERS:
            err(f"{path.stem} trigger {trigger.get('type')!r} is unsupported")
        if trigger.get("type") == "event" and not trigger.get("event"):
            err(f"{path.stem} event trigger needs trigger.event")
        if trigger.get("type") == "schedule" and not trigger.get("cron"):
            err(f"{path.stem} schedule trigger needs trigger.cron")
        steps = walk_steps(flow)
        if not steps:
            err(f"{path.stem} has no steps")
            continue
        ids = [step.get("id") for step in steps]
        if any(not step_id for step_id in ids):
            err(f"{path.stem} has a step without an id")
        if len(ids) != len(set(ids)):
            err(f"{path.stem} has duplicate step ids")
        if not any(step.get("type") == "complete" for step in steps):
            err(f"{path.stem} has no complete step")
        known = {step_id for step_id in ids if step_id}
        graph: dict[str, list[str]] = {step_id: [] for step_id in known}
        for step in steps:
            if step.get("type") not in STEP_TYPES:
                err(f"{path.stem} step {step.get('id')} type {step.get('type')} is not executable")
            if step.get("type") == "ask" and step.get("choices_from"):
                if not str(step.get("empty_message") or "").strip():
                    err(f"{path.stem} step {step.get('id')} choices_from needs empty_message")
            if step.get("type") == "tool":
                tool = str(step.get("tool") or "")
                if not tool:
                    err(f"{path.stem} step {step.get('id')} tool is empty")
                if tool.startswith("storage.") or tool.startswith("storage/"):
                    err(f"{path.stem} step {step.get('id')} targets platform storage")
                if tool.startswith("entity."):
                    if step.get("execution") != "runtime":
                        err(f"{path.stem} step {step.get('id')} entity tool must use execution runtime")
                    parts = tool.split(".")
                    if len(parts) != 3 or parts[2] not in ENTITY_OPS:
                        err(f"{path.stem} step {step.get('id')} tool {tool} is not a canonical entity operation")
                    elif parts[1] not in entities:
                        err(f"{path.stem} step {step.get('id')} targets unknown entity {parts[1]}")
            for pointer in ("next", "then", "else"):
                target = step.get(pointer)
                if target:
                    if target not in known:
                        err(f"{path.stem} step {step.get('id')} {pointer} -> unknown {target}")
                    elif step.get("id") in graph:
                        graph[step["id"]].append(target)
        color: dict[str, int] = {}

        def visit(node: str) -> bool:
            state = color.get(node, 0)
            if state == 1:
                return True
            if state == 2:
                return False
            color[node] = 1
            for nxt in graph.get(node, []):
                if visit(nxt):
                    return True
            color[node] = 2
            return False

        for node in graph:
            if visit(node):
                err(f"{path.stem} step graph cycles through {node}")
                break

    nav_path = app / "ui" / "navigation.yaml"
    pages_path = app / "ui" / "pages.yaml"
    widgets_path = app / "ui" / "widgets.yaml"
    if pages_path.is_file() and nav_path.is_file() and widgets_path.is_file():
        pages = load_yaml(pages_path) or []
        nav = load_yaml(nav_path) or []
        widgets = load_yaml(widgets_path) or []
        page_ids = {page.get("id") for page in pages if isinstance(page, dict)}
        widget_ids = {widget.get("id") for widget in widgets if isinstance(widget, dict)}
        for page in pages:
            if not isinstance(page, dict):
                continue
            host = page.get("host")
            if host and host not in HOST_PAGES:
                err(f"page {page.get('id')} host {host} is unsupported")
            for place in page.get("widgets") or []:
                if place.get("widget") not in widget_ids:
                    err(f"page {page.get('id')} references unknown widget {place.get('widget')}")
        for item in nav:
            if not isinstance(item, dict):
                continue
            icon = item.get("icon")
            if icon and icon not in ICONS:
                err(f"navigation {item.get('id')} icon {icon} is outside the host set")
            page = item.get("page") or item.get("id")
            if page not in page_ids:
                err(f"navigation {item.get('id')} points at unknown page {page}")
        for widget in widgets:
            if not isinstance(widget, dict):
                continue
            if widget.get("type") not in WIDGET_KINDS:
                err(f"widget {widget.get('id')} kind {widget.get('type')} is unsupported")
            if widget.get("type") == "form":
                if widget.get("source"):
                    err(f"form widget {widget.get('id')} must not declare a source")
                options = widget.get("options") or {}
                action = options.get("action") or {}
                if not action.get("trigger") and not action.get("emit"):
                    err(f"form widget {widget.get('id')} needs an action trigger or emit")
                if action.get("trigger") and action["trigger"] not in flow_ids:
                    err(f"form widget {widget.get('id')} trigger {action.get('trigger')} is not a flow")
                for field in options.get("fields") or []:
                    if field.get("type", "text") not in FORM_TYPES:
                        err(f"form widget {widget.get('id')} field type {field.get('type')} is unsupported")

    return errors


def run_binary(binary: Path, app_id: str) -> tuple[bool, str]:
    completed = subprocess.run(
        [str(binary), str(APPS / app_id)],
        check=False,
        capture_output=True,
        text=True,
    )
    output = (completed.stdout + completed.stderr).strip()
    return completed.returncode == 0, output


def main() -> int:
    missing = [app_id for app_id in REFERENCE_APPS if not (APPS / app_id / "manifest.yaml").is_file()]
    failures: list[str] = []
    for app_id in REFERENCE_APPS:
        if app_id in missing:
            failures.append(f"{app_id}: package directory is missing")
            continue
        failures.extend(validate_app(app_id))

    binaries = binary_candidates()
    if binaries:
        binary = binaries[0]
        print(f"platform validator: {binary}")
        for app_id in REFERENCE_APPS:
            if app_id in missing:
                continue
            ok, output = run_binary(binary, app_id)
            print(f"command: {binary} {APPS / app_id}")
            print(output)
            if not ok:
                failures.append(f"{app_id}: platform validator failed")
    else:
        print("platform binary did not run")

    if failures:
        print("invalid packages:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1
    print("reference packages passed contract checks:", ", ".join(REFERENCE_APPS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
