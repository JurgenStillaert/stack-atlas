# Run Stack Atlas locally with Docker

Stack Atlas includes the English-language [LangChain in Python course](langchain-python-curriculum.md). Its twenty chapters each include a quiz and a Python assignment. Four block reviews and three final projects revisit the skills on new cases. All graded work runs locally. The first Docker build needs an internet connection to download dependencies.

## Start

Install Docker Desktop with Linux containers on Windows or macOS, or Docker Engine with the Compose plugin on Linux. From the project directory, run

```sh
docker compose up --build -d --wait
```

Open [the local app](http://localhost:54896) and choose **Start learning**. Your local workspace opens immediately. The course outline also offers a short Python prerequisite check. **Run example** executes the worked example in the lesson notes. **Run** executes your own code, **Check exercise** grades it, and **Resume learning** returns you to your saved work.

To stop both services, run `docker compose down`. To start them again, run `docker compose up -d --wait`. The named `learner-data` volume holds your local profile, session secret, drafts, and progress across restarts and rebuilds. Keep this volume when stopping the app. To inspect service status or startup errors, run `docker compose ps` or `docker compose logs --tail=60 web runner`.

## Learn in the workspace

Select **LangChain in Python** in the dashboard’s course library. Search its outline by skill or lesson, then open the success criteria before editing. The workspace lets you run a worked example, test custom inputs, inspect each failed check and compare your draft with the reference. Each quiz remembers your choices and current question in this browser for your local profile. The dashboard’s **Lab notebook** and **Skill evidence** use your local database and remain available when you reopen the app. Each final project has a first release and a separate change request so you can revisit both drafts.

Existing installations keep their original learner records. A browser with an existing sign-in session reopens its previous work. A fresh browser opens the most recently signed-in profile when several are present. Use **Saved profiles** in the sidebar to switch between older profiles on this computer. Anyone with access to the local app can open them.

## Optional OpenAI tutor and live model

The local exercises work immediately with scripted LangChain model responses. To connect the tutor or run an exercise with OpenAI, open `.env` next to `compose.yaml`. If the file does not exist, copy `.env.example` to `.env`. Set `OPENAI_API_KEY` to your own provider key and `OPENAI_MODEL` to a model available to your account. You can also set these as environment variables in the shell where you start Compose. Shell values take precedence over the file. The project ignores `.env` in Git and in the Docker build context.

Apply changes with `docker compose up -d --wait`, then reload the app. In any lesson or the chapter assignment, open **Ask tutor** above the lesson notes. Ask a question in your own words or choose **Small hint**, **Walk me through it**, or **Full solution**. The tutor gets the current lesson and recent conversation turns. Select **Include editor code** to attach your current draft. The conversation lasts while the lesson is open. The full solution comes from the course and opens alongside your draft.

With a configured key, tutor questions, hints, walkthroughs and the optional live-model exercise previews in chapter 1 can use OpenAI credits. Without a key, hints, walkthroughs and reference solutions come from the local course. The app labels each answer’s source. Local previews and automatic checks use bundled models, documents, traces and test cases. Live exercise runs are available for the built-in LangChain lessons shipped with the app. Downloaded course versions can use local exercise runs and the server-side tutor. Choose programming course packages from publishers you trust because the runner executes their examples when you run them.

## Where code and data run

The `web` container serves the bundled editor and stores your work in SQLite. Docker publishes host port 54896 on the loopback interface and forwards it to port 8000 inside the container. To choose another host port, set `TUTORIALS_PORT` in `.env`, run the start command again, and open the new address.

The `runner` container executes each submission in a separate Python process on this computer. It has a read-only image, a temporary workspace, and limits on output, run time, memory, and concurrency. It has no published host port or learner-data volume. This setup is intended for a personal local learning environment. The first chapter uses the CPU.

## Work on the project

To add or expand a course in Codex, use the [course authoring prompt](course-prompt.md). Supply the topic and its official documentation start URL.

| Directory | Use |
| --- | --- |
| `src/app/` | Django local profiles, progress, drafts, quiz grading, and the runner API client. |
| `src/frontend/` | React interface and bundled Monaco editor. |
| `src/courses/langchain-python/` | English course material, sources, starter code, solutions, and exercise cases. |
| `src/runners/` | Local Python execution service and course runtime dependencies. |

After editing code or course material, run `docker compose up --build -d --wait`. Run the Django tests and the course/runner tests in their built environments with

```sh
docker compose exec web python manage.py test app
docker compose run --rm --no-deps runner python -m unittest discover -s runners -v
```
