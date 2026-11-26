#!/usr/bin/env python3
"""Create a read-only local snapshot of a Feishu Base.

The script only calls read shortcuts. It writes normalized JSON/CSV files under
the requested local output directory and never mutates the remote Base.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


EXCLUDED_FIELD_TYPES = {"attachment", "button", "link"}
LARK_CLI_SCRIPT: Path | None = None


def run_lark(*args: str) -> dict[str, Any]:
    if LARK_CLI_SCRIPT is None:
        command = ["lark-cli", *args, "--as", "user"]
    else:
        command = [
            r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(LARK_CLI_SCRIPT),
            *args,
            "--as",
            "user",
        ]
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"lark-cli exited {completed.returncode}: {completed.stderr or completed.stdout}"
        )
    payload = json.loads(completed.stdout)
    if payload.get("ok") is not True:
        raise RuntimeError(f"lark-cli failed: {payload}")
    return payload["data"]


def safe_name(value: str) -> str:
    value = re.sub(r'[<>:"/\\|?*]+', "_", value).strip().rstrip(".")
    return value or "table"


def cell_to_csv(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def fetch_table(base_token: str, table: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    table_id = table["id"]
    field_data = run_lark(
        "base",
        "+field-list",
        "--base-token",
        base_token,
        "--table-id",
        table_id,
    )
    all_fields = field_data["fields"]
    selected_fields = [
        field for field in all_fields if field.get("type") not in EXCLUDED_FIELD_TYPES
    ]

    field_chunks = [selected_fields[index:index + 50] for index in range(0, len(selected_fields), 50)]
    rows: list[dict[str, Any]] = []
    offset = 0
    revision = table.get("rev")
    while True:
        merged: dict[str, dict[str, Any]] = {}
        page_order: list[str] = []
        page_has_more = False
        page_count = 0
        for chunk_index, field_chunk in enumerate(field_chunks):
            args = [
                "base",
                "+record-list",
                "--base-token",
                base_token,
                "--table-id",
                table_id,
                "--offset",
                str(offset),
                "--limit",
                "200",
                "--format",
                "json",
            ]
            for field in field_chunk:
                args.extend(["--field-id", field["id"]])
            page = run_lark(*args)
            names = page["fields"]
            current_ids = page["record_id_list"]
            if chunk_index == 0:
                page_order = current_ids
                page_has_more = bool(page.get("has_more"))
                page_count = len(page.get("data", []))
            elif current_ids != page_order:
                raise RuntimeError(
                    f"Record order changed while reading field chunks for table {table_id} at offset {offset}"
                )
            for record_id, values in zip(current_ids, page["data"]):
                row = merged.setdefault(record_id, {"_record_id": record_id})
                row.update({name: value for name, value in zip(names, values)})
            revision = page.get("rev", revision)

        rows.extend(merged[record_id] for record_id in page_order)
        if not page_has_more:
            break
        if page_count == 0:
            raise RuntimeError(f"Pagination stalled for table {table_id} at offset {offset}")
        offset += page_count

    metadata = {
        "id": table_id,
        "name": table["name"],
        "revision": revision,
        "remote_record_count": table.get("records_count"),
        "snapshot_record_count": len(rows),
        "all_field_count": len(all_fields),
        "snapshot_field_count": len(selected_fields),
        "excluded_field_types": sorted(EXCLUDED_FIELD_TYPES),
        "fields": [
            {
                "id": field["id"],
                "name": field["name"],
                "type": field.get("type"),
                "multiple": field.get("multiple"),
                "description": field.get("description"),
            }
            for field in all_fields
        ],
    }
    return metadata, rows


def write_table(output_dir: Path, metadata: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    stem = safe_name(metadata["name"])
    json_path = output_dir / f"{stem}.json"
    csv_path = output_dir / f"{stem}.csv"
    json_path.write_text(
        json.dumps({"metadata": metadata, "records": rows}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    columns = ["_record_id"]
    columns.extend(
        field["name"]
        for field in metadata["fields"]
        if field["type"] not in EXCLUDED_FIELD_TYPES
    )
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({column: cell_to_csv(row.get(column)) for column in columns})


def main() -> None:
    global LARK_CLI_SCRIPT
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-token", required=True)
    parser.add_argument("--source-title", required=True)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--lark-cli-script", type=Path)
    args = parser.parse_args()
    LARK_CLI_SCRIPT = args.lark_cli_script

    args.output_dir.mkdir(parents=True, exist_ok=True)
    blocks = run_lark("base", "+base-block-list", "--base-token", args.base_token)["blocks"]
    tables = [block for block in blocks if block.get("type") == "table"]
    non_tables = [block for block in blocks if block.get("type") != "table"]

    table_metadata = []
    for table in tables:
        metadata, rows = fetch_table(args.base_token, table)
        write_table(args.output_dir, metadata, rows)
        table_metadata.append(metadata)

    manifest = {
        "source_title": args.source_title,
        "source_url": args.source_url,
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "read-only local snapshot",
        "tables": table_metadata,
        "other_blocks": non_tables,
        "notes": [
            "The remote Feishu Base was not modified.",
            "Attachment, button and relation-link fields are described in metadata but excluded from record snapshots.",
            "This snapshot is evidence, not a live source. Re-run the sync to refresh it.",
        ],
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "output_dir": str(args.output_dir),
        "tables": [
            {
                "name": item["name"],
                "records": item["snapshot_record_count"],
                "fields": item["all_field_count"],
            }
            for item in table_metadata
        ],
        "other_blocks": len(non_tables),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
