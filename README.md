# Stack Atlas

Stack Atlas is a local learning app for programming and desktop software. Read the lesson, try the task, and get feedback alongside your work. The public catalog distributes versioned courses. Your exercises run on your computer, and your drafts, notes and results stay there.

**[Browse the course catalog](https://jurgenstillaert.github.io/stack-atlas/)** · **[Download a release](https://github.com/JurgenStillaert/stack-atlas/releases)**

## Start on your computer

Install Docker Desktop with Linux containers or Docker Engine with the Compose plugin. If you have Git, run the following commands. You can also download the repository using **Code → Download ZIP**, extract it and run the last command inside the extracted folder.

```sh
git clone https://github.com/JurgenStillaert/stack-atlas.git
cd stack-atlas
docker compose up --build -d --wait
```

Open **[Stack Atlas on localhost:54896](http://localhost:54896)**. The dashboard opens directly with a local learner profile. The first build needs internet access to download dependencies. You can complete both courses without an AI provider key.

| Course | What you do | Where to find it |
| --- | --- | --- |
| **LangChain in Python** | Work through 20 chapters with a Python editor, local checks, chapter assignments, four review quizzes and three final projects. | Included at startup. |
| **LibreOffice Calc · Dispatch desk** | Sort a dispatch list, filter one team’s records and deliver a checked CSV. This introductory chapter includes a quiz and a practical assignment. | Choose **Browse courses → Install course**. Install LibreOffice Calc separately to do the desktop exercises. |

![A Calc lesson with the instructions, practice table, starter CSV and local submission checker](docs/images/calc-lesson.png)

## Install a course or update

- **From the app**, open **Browse courses**, choose **Install course**, then **Open course**. A newer published version offers an update button.
- **From the website**, download a course ZIP and import it using **Browse courses → Import ZIP**. Select the ZIP itself. This also works when transferring a course to an offline computer with Stack Atlas already installed.
- When the public catalog is unreachable, the app can offer the catalog snapshot from its Docker build. To use that snapshot without network lookups, set `STACK_ATLAS_CATALOG_URL=` in your local `.env` and run `docker compose up -d --wait`.

Programming lessons use a fullscreen-capable Monaco editor and a local Python runner. Import programming courses from a publisher you trust, since running a worked example executes the lesson’s code. Application lessons let you download a starter file, work in the desktop app and return to check an export or complete a guided self-review. In the Calc filtering lesson you can compare your own screenshot with the reference image directly in your browser.

## Progress and optional AI

Docker stores progress and notes in the `learner-data` volume and installed courses in `course-library`. Unsubmitted quiz choices are kept in the current browser. To stop the app, use `docker compose down`. Restart with `docker compose up -d --wait`. Keep both named volumes when you want to keep your work. Older installations with several saved profiles can switch between them locally.

Local hints, walkthroughs and reference solutions work offline. To ask the live AI tutor your own questions, copy `.env.example` to `.env` if needed, set your own `OPENAI_API_KEY` and `OPENAI_MODEL`, then run `docker compose up -d --wait`. Live requests use your provider account. The tutor includes editor code only when you select it. The local `.env` is excluded from Git and the Docker build. The app binds to the loopback address for personal use.

## Create and share a course

In Codex, open a checkout of this repository and provide the topic and the start URL of its official documentation. For example:

```text
$stack-atlas-course
Topic: LibreOffice Calc
Official documentation start URL: https://help.libreoffice.org/latest/en-US/text/scalc/main0000.html
```

The [authoring prompt](docs/course-prompt.md) also works directly. Course material belongs under `src/courses/<course-id>/`. Curriculum plans belong under `docs/`. Preserve lesson IDs and increment the course version when publishing changed material. See [authoring application lessons](docs/application-lessons.md) for CSV checks and visual self-review. Additional programming runtimes require an adapter in the local app.

From the project root, use Python 3.12 to build the catalog, website and shareable packages:

```sh
python src/publish_catalog.py --output dist/catalog
```

Import a ZIP from `dist/catalog/packages/` on a test installation to verify the learner experience. A file can be shared directly. In this repository, the publication workflow builds the catalog on pushes to `main` and deploys it to GitHub Pages. A version tag such as `v1.1.0` creates a GitHub Release with the course ZIPs and catalog index. Fork maintainers can enable **Settings → Pages → GitHub Actions** and set `STACK_ATLAS_CATALOG_URL` to their own HTTPS index.

## Develop and test

```sh
docker compose exec web python manage.py test app
docker compose run --rm --no-deps runner python -m unittest discover -s runners -v
```

See the [local development guide](docs/local-development.md) for service settings, model setup and diagnostics, and the [LangChain curriculum](docs/langchain-python-curriculum.md) for chapter and project briefs.
