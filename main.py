
import csv
import json
import mailbox
import re
import sys

from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup


events = []
errors = []

TIMEZONES = {
    "UTC": 0,
    "GMT": 0,
    "EDT": -4,
    "EST": -5,
    "PDT": -7,
    "PST": -8
}


def normalise_timestamp(value):
    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).astimezone(timezone.utc) if (
            datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).tzinfo is not None
        ) else None
    except ValueError:
        pass

    try:
        date, zone = value.rsplit(" ", 1)

        if zone in TIMEZONES:
            dt = datetime.strptime(
                date, "%b %d, %Y, %I:%M:%S %p"
            )

            return dt.replace(
                tzinfo=timezone(
                    timedelta(hours=TIMEZONES[zone])
                )
            ).astimezone(timezone.utc)
    except ValueError:
        pass

    try:
        dt = parsedate_to_datetime(value)

        if dt.tzinfo is not None:
            return dt.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        pass

    return None


def add_event(timestamp, source, event_type, description,
              device="", reference=""):

    if not timestamp:
        return

    timestamp = str(timestamp)
    dt = normalise_timestamp(timestamp)

    events.append({
        "timestamp_utc": dt.isoformat() if dt else "",
        "original_timestamp": timestamp,
        "source_file": str(source.relative_to(root)),
        "source_reference": reference,
        "event_type": event_type,
        "description": description,
        "device": device,
        "timestamp_status": (
            "Converted using recorded timezone"
            if dt else "Unresolved"
        )
    })


def parse_json(file):
    with file.open(encoding="utf-8-sig") as f:
        data = json.load(f)

    if not isinstance(data, list):
        return

    for index, item in enumerate(data):
        if not isinstance(item, dict):
            continue

        if "install" in item:
            record = item["install"]
            title = record.get("doc", {}).get("title", "")
            device = record.get(
                "deviceAttribute", {}
            ).get("model", "")

            add_event(
                record.get("firstInstallationTime"),
                file,
                "APP_INSTALLATION",
                title,
                device,
                f"JSON record {index}"
            )

            add_event(
                record.get("lastUpdateTime"),
                file,
                "APP_LAST_UPDATE",
                title,
                device,
                f"JSON record {index}"
            )

        elif "libraryDoc" in item:
            record = item["libraryDoc"]

            add_event(
                record.get("acquisitionTime"),
                file,
                "APP_ACQUISITION",
                record.get("doc", {}).get("title", ""),
                reference=f"JSON record {index}"
            )


def parse_html(file):
    soup = BeautifulSoup(
        file.read_text(encoding="utf-8", errors="replace"),
        "html.parser"
    )

    pattern = (
        r"[A-Z][a-z]{2} \d{1,2}, \d{4}, "
        r"\d{1,2}:\d{2}:\d{2} [AP]M [A-Z]{2,5}"
    )

    for index, block in enumerate(
        soup.select(".outer-cell")
    ):
        text = block.get_text(" ", strip=True)
        match = re.search(pattern, text)

        if match:
            add_event(
                match.group(),
                file,
                "GOOGLE_ACTIVITY",
                text,
                reference=f"HTML activity block {index}"
            )


def parse_mbox(file):
    messages = mailbox.mbox(str(file), create=False)

    try:
        for index, message in enumerate(messages):
            timestamp = message.get("Date", "")

            description = (
                f"From: {message.get('From', '')} | "
                f"To: {message.get('To', '')} | "
                f"Subject: {message.get('Subject', '')}"
            )

            add_event(
                timestamp,
                file,
                "EMAIL",
                description,
                reference=(
                    f"MBOX message {index}; "
                    f"Message-ID: {message.get('Message-ID', '')}"
                )
            )
    finally:
        messages.close()


if len(sys.argv) != 2:
    sys.exit('Usage: python3 timeline.py "/path/to/Takeout"')

root = Path(sys.argv[1]).expanduser().resolve()

if not root.is_dir():
    sys.exit("Error: Evidence directory not found.")

for file in sorted(root.rglob("*")):
    if not file.is_file() or file.is_symlink():
        continue

    # Exclude Autopsy-generated case directories.
    if any(
        part.startswith("Case_100_USB_Takeout")
        for part in file.relative_to(root).parts
    ):
        continue

    try:
        if file.suffix.lower() == ".json":
            parse_json(file)

        elif file.name.lower() == "myactivity.html":
            parse_html(file)

        elif file.suffix.lower() == ".mbox":
            parse_mbox(file)

    except Exception as error:
        errors.append(f"{file}: {error}")


events.sort(
    key=lambda event: (
        not bool(event["timestamp_utc"]),
        event["timestamp_utc"]
    )
)

output = Path.cwd() / "forensic_timeline.csv"

if output.is_relative_to(root):
    sys.exit("Run the script outside the evidence directory.")

fields = [
    "timestamp_utc",
    "original_timestamp",
    "source_file",
    "source_reference",
    "event_type",
    "description",
    "device",
    "timestamp_status"
]

with output.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(events)

print("\nFORENSIC TIMELINE GENERATOR")
print("=" * 45)
print(f"Events extracted: {len(events)}")
print(f"Parsing errors: {len(errors)}")
print(f"Output: {output}")

for error in errors:
    print(f"WARNING: {error}")
