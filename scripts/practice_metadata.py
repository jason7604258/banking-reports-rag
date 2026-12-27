import json

with open("data/source_manifest.json", encoding="utf-8") as file:
    manifest = json.load(file)

reports = manifest["sources"]
print(len(reports))

target_year = 2025
matched_reports = []

for report in reports:
    if report["report_year"] == target_year:
        matched_reports.append(report)

print(len(matched_reports))

if len(matched_reports) == 0:
    print(f"找不到 {target_year} 年的年報")

for report in matched_reports:
    print(report["title"])