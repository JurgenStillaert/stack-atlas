---
name: stack-atlas-course
description: Build or extend a downloadable Stack Atlas tutorial from a topic and its official documentation URL, including programming and desktop application courses.
---

Read `docs/course-prompt.md` in the Stack Atlas repository. Use the supplied topic and documentation start URL as its two inputs. Choose a coding or application activity for each lesson according to what the learner should actually do.

For an application activity, use the installed app’s labels and version, provide original practice files and use either a verifiable result or explicit self-assessment. For a programming exercise, target a compatible local runner. Preserve course and lesson IDs when revising material.

Build the distribution with `python src/publish_catalog.py --output dist/catalog`; verify the exported ZIP through the local **Browse courses** flow using isolated learner data. Return the course plan and package paths. Publish externally when the user requests publication.
