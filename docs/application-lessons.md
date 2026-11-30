# Author a desktop application lesson

The [LibreOffice Calc course](../src/courses/libreoffice-calc/course.json) contains two lessons, a quiz and a chapter assignment. It runs through the same local dashboard as programming courses. The learner uses their own installation of Calc.

Set the course’s `courseType` to `application`. For each practical lesson, write an objective, explanation, task, ordered steps, skill, official source, optional ordered hints and a reference explanation in `solution`. Provide the `hints` list even when it is empty. Use `kind: "assignment"` for a chapter project. The same chapter assessment format works for both types of course.

## A checkable CSV deliverable

Attach an `activity` to the lesson. The browser turns the authored rows into real UTF-8 CSV downloads.

```json
{
  "type": "csv-table",
  "application": "LibreOffice Calc",
  "criteria": ["Keep each record intact and sort Visits from highest to lowest."],
  "starterFile": {
    "name": "jobs.csv",
    "rows": [["Job", "Visits"], ["North", "4"], ["West", "7"]]
  },
  "referenceFile": {
    "name": "ranked-jobs.csv",
    "rows": [["Job", "Visits"], ["West", "7"], ["North", "4"]]
  }
}
```

The checker accepts a UTF-8 CSV up to 128 KiB with comma, semicolon or tab separators. It checks the column names, the set of complete records including duplicates, and their order. Use this exercise when the exported values and ordering are the learning outcome. An ODS or XLSX workbook’s formulas, pivot tables and styling require a different checker.

## A visual or procedural activity

Use a checklist for outcomes the learner can observe in the application, such as a reversible filter, a layer arrangement or the lighting in a render. Each criterion should describe one observable result. A recorded self-review contributes to lesson completion. The dashboard records automatic file checks separately.

```json
{
  "type": "checklist",
  "application": "LibreOffice Calc",
  "criteria": [
    "My filtered sheet contains only North jobs.",
    "Choosing All restores the four original jobs."
  ],
  "starterAsset": {"path": "jobs.ods", "label": "Download the practice workbook"},
  "referenceAsset": {"path": "north-view.png", "label": "The two visible North jobs"}
}
```

Put file assets under the course’s `assets/` directory. Use paths relative to that directory and include each referenced file when packaging. Learners reveal reference materials on request. A reference PNG, JPEG or WebP lets them compare a screenshot from their own application with the expected result. Their screenshot stays in the browser. Other supported reference assets are downloadable. A checklist may also use `starterFile` or `referenceFile` for a table.

Verify an exported correct result, a plausible mistake and a completeness check. For a visual lesson, verify that the reference opens, that a local screenshot appears alongside it and that recording the checklist persists after a reload.
