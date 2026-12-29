"""Check listings.js for mistakes. Exits with an error if any are found.

With --against OLD_FILE, also check that an update did not remove listings or change too much at once.
"""
import sys
from datetime import date, timedelta
from listings import load

REQUIRED = ["id", "title", "org", "type", "country", "url", "state", "intl", "basis"]
ALLOWED = {
    "type": {"Internship", "Predoc or RA", "PhD place", "Scholarship", "Graduate role", "Postdoc", "Conference", "Grant"},
    "state": {"open", "watch", "closed"},
    "intl": {"yes", "no", "check"},
    "basis": {"official", "secondary"},
}


def check(rows, today):
    errors, ids, names = [], set(), set()
    for number, row in enumerate(rows, 1):
        name = row.get("id") or f"row {number}"
        for field in REQUIRED:
            if not str(row.get(field, "")).strip():
                errors.append(f"{name}: {field} is empty")
        for field, options in ALLOWED.items():
            if row.get(field) and row[field] not in options:
                errors.append(f"{name}: {field} is '{row[field]}', expected one of {sorted(options)}")
        dates = {}
        for field in ("opens", "closes", "checked"):
            if row.get(field):
                try:
                    dates[field] = date.fromisoformat(row[field])
                except ValueError:
                    errors.append(f"{name}: {field} is not a real date (YYYY-MM-DD): {row[field]}")
        if "opens" in dates and "closes" in dates and dates["opens"] > dates["closes"]:
            errors.append(f"{name}: opens after it closes")
        # One day of slack, because Australia is ahead of the server's clock.
        if "checked" in dates and dates["checked"] > today + timedelta(days=1):
            errors.append(f"{name}: checked date is in the future")
        if row.get("url") and not row["url"].startswith("https://"):
            errors.append(f"{name}: link must start with https://")
        if row.get("id") in ids:
            errors.append(f"{name}: id is used twice")
        ids.add(row.get("id"))
        key = (row.get("title", "").lower(), row.get("org", "").lower())
        if key in names:
            errors.append(f"{name}: same title and organisation as another listing")
        names.add(key)
    return errors


def compare(rows, old, limit=25):
    errors = []
    new = {row["id"]: row for row in rows}
    before = {row["id"]: row for row in old}
    for gone in before.keys() - new.keys():
        errors.append(f"{gone}: was removed. Set it to closed instead of deleting it")
    changed = [i for i in new if new[i] != before.get(i)]
    if len(changed) > limit:
        errors.append(f"{len(changed)} listings changed at once, the limit is {limit}. A person should review this update")
    for i in changed:
        was = before.get(i)
        if was and new[i].get("checked", "") < was.get("checked", ""):
            errors.append(f"{i}: checked date went backwards")
        if was and any(new[i].get(f) != was.get(f) for f in ("opens", "closes", "state", "intl")) and new[i].get("checked") == was.get("checked"):
            errors.append(f"{i}: dates or eligibility changed, but the checked date did not")
        if not was and not new[i].get("checked"):
            errors.append(f"{i}: new listing without a checked date")
    return errors


if __name__ == "__main__":
    try:
        listings = load()
    except ValueError as problem:
        sys.exit(f"listings.js cannot be read. Look for a missing comma or quote mark.\n{problem}")
    found = check(listings, date.today())
    if len(sys.argv) == 3 and sys.argv[1] == "--against":
        found += compare(listings, load(sys.argv[2]))
    print("\n".join(found) or f"{len(listings)} listings, no mistakes found")
    sys.exit(1 if found else 0)
