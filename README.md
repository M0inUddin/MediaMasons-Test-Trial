# Automated Book Generation System

FastAPI backend for a human-in-the-loop book generation workflow. It imports or creates book requests, uses the OpenAI Responses API to generate outlines and chapters, stores workflow state in Supabase, pauses at editor review gates, and compiles approved drafts into DOCX, PDF, and TXT files.

The system is designed for editorial control rather than fully unattended generation: every major transformation is persisted, versioned, and gated so an editor can approve, revise, regenerate, or pause the workflow.

## What It Does

- Imports book requests from `inputs/book_generation_requests.xlsx`.
- Creates book workflows directly through the `/books` API.
- Generates outlines from editor-provided outline notes.
- Optionally enables OpenAI web search when a book has `research_mode=web`.
- Generates chapters one at a time using the outline, chapter notes, and previous chapter summaries.
- Records outline and chapter versions for auditability.
- Stores workflow state, review state, notifications, and output metadata in Supabase.
- Sends SMTP email notifications, with optional Microsoft Teams webhook support.
- Compiles final manuscripts into DOCX, PDF, and TXT under `outputs/`.
- Uploads generated files to a private Supabase Storage bucket.

## Architecture

```text
app/
  api/                 FastAPI dependencies and authentication wiring
  core/                Settings, logging, security, and application exceptions
  models/              Workflow status enums
  repositories/        Supabase database and storage access
  routers/             HTTP routes for auth, books, health, and workflow actions
  schemas/             Pydantic request/response models
  services/            Workflow, AI, review, notification, input, and compilation logic
database/
  schema.sql           Supabase schema, indexes, and Storage bucket setup
inputs/
  book_generation_requests.xlsx
outputs/
  <book-id>/final_draft.{txt,docx,pdf}
```

The code follows a simple layered structure:

- **Routers** expose the HTTP API and validate request bodies.
- **Services** enforce workflow rules and orchestrate generation, review, notifications, and compilation.
- **Repositories** isolate Supabase table and Storage operations.
- **Core** modules centralize configuration, JWT handling, logging, and structured errors.

## Data Transformation Flow

```mermaid
flowchart TD
    A["Editor request<br/>Excel row or POST /books"] --> B["Book record<br/>public.books"]
    B --> C{"Has notes_on_outline_before?"}
    C -- "No" --> P1["Pause workflow<br/>book_output_status=paused"]
    C -- "Yes" --> D["Generate outline<br/>OpenAI Responses API"]
    D --> E["Persist outline<br/>books.outline + outline_versions"]
    E --> N1["Notify editor<br/>outline_ready"]
    N1 --> F{"Outline review"}
    F -- "no_notes_needed" --> G["Ready for chapters<br/>book_output_status=chapters_in_progress"]
    F -- "yes + regenerate" --> D
    F -- "yes/no without regeneration" --> P2["Pause for editor action"]
    G --> H["Generate chapter N<br/>outline + prior summaries + notes"]
    H --> I["Persist chapter<br/>chapters + chapter_versions"]
    I --> J{"Chapter review"}
    J -- "no_notes_needed" --> K["Chapter approved"]
    J -- "yes + regenerate" --> H
    J -- "yes/no without regeneration" --> P3["Chapter pending or waiting_for_notes"]
    K --> L{"All required chapters generated?"}
    L -- "No" --> H
    L -- "Yes" --> M{"Final review"}
    M -- "no_notes_needed or final notes" --> O["Ready to compile<br/>book_output_status=ready_to_compile"]
    M -- "no" --> P4["Pause final output"]
    O --> Q["Compile manuscript<br/>DOCX, PDF, TXT"]
    Q --> R["Write local files<br/>outputs/&lt;book-id&gt;/"]
    R --> S["Upload to Supabase Storage<br/>book-outputs bucket"]
    S --> T["Record output metadata<br/>public.outputs"]
    T --> U["Notify editor<br/>final_compiled"]
    U --> V["Workflow complete<br/>book_output_status=compiled"]
```

## Tech Stack

- Python FastAPI application served by Uvicorn.
- Pydantic and `pydantic-settings` for validation and environment configuration.
- Supabase Postgres tables for books, chapters, versions, users, notifications, and outputs.
- Supabase Storage for generated manuscript files.
- OpenAI Responses API for outline, chapter, and summary generation.
- OpenAI web search tool when `research_mode=web` and `OPENAI_WEB_SEARCH_ENABLED=true`.
- OpenPyXL for Excel import.
- `python-docx` and ReportLab for DOCX and PDF generation.
- SMTP and optional Teams webhook notifications.
- JWT bearer authentication for protected APIs.

## Requirements

- Python 3.11 or newer.
- A Supabase project.
- Supabase server-side secret key (`sb_secret_...`) or legacy `service_role` JWT.
- OpenAI API key with access to the configured model.
- SMTP credentials if email notifications are enabled.

## Setup

1. Create and activate a virtual environment.

```bash
python -m venv .venv
.venv\Scripts\activate
```

On macOS or Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Create local configuration.

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

4. Fill in `.env`.

At minimum, set:

- `JWT_SECRET_KEY`
- `AUTH_REGISTRATION_KEY`
- `OPENAI_API_KEY`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

Use a Supabase server-side secret key (`sb_secret_...`) or a legacy `service_role` JWT. Do not use a Supabase publishable key; the app validates this because Storage uploads require service-role access.

5. Create the database schema.

Run `database/schema.sql` in the Supabase SQL editor. The script is safe to re-run because it uses `create ... if not exists` and creates the private `book-outputs` Storage bucket if it is missing.

6. Start the API.

```bash
uvicorn app.main:app --reload
```

7. Open the interactive API docs.

```text
http://localhost:8000/docs
```

## Environment Variables

| Variable                    | Purpose                                                                   | Default                                |
| --------------------------- | ------------------------------------------------------------------------- | -------------------------------------- |
| `APP_ENV`                   | Environment label used by the app.                                        | `local`                                |
| `APP_NAME`                  | FastAPI application title.                                                | `book-generation-system`               |
| `APP_BASE_URL`              | Base URL used for local app references.                                   | `http://localhost:8000`                |
| `LOG_LEVEL`                 | Python logging level.                                                     | `INFO`                                 |
| `JWT_SECRET_KEY`            | Secret used to sign access tokens. Must be at least 32 characters.        | Required                               |
| `JWT_ALGORITHM`             | JWT signing algorithm.                                                    | `HS256`                                |
| `JWT_ACCESS_TOKEN_MINUTES`  | Access token lifetime.                                                    | `60`                                   |
| `AUTH_REGISTRATION_KEY`     | Private key required by `/auth/register`. Must be at least 16 characters. | Required                               |
| `OPENAI_API_KEY`            | OpenAI API key.                                                           | Required                               |
| `OPENAI_MODEL`              | Model used for generation.                                                | `gpt-5.5`                              |
| `OPENAI_MAX_OUTPUT_TOKENS`  | Maximum output tokens per generation call.                                | `60000`                                |
| `OPENAI_REASONING_EFFORT`   | Reasoning effort sent to the Responses API.                               | `low`                                  |
| `OPENAI_WEB_SEARCH_ENABLED` | Allows web search tool calls for books with `research_mode=web`.          | `true`                                 |
| `SUPABASE_URL`              | Supabase project URL.                                                     | Required                               |
| `SUPABASE_SERVICE_ROLE_KEY` | Supabase service-role credential for database and Storage access.         | Required                               |
| `SUPABASE_STORAGE_BUCKET`   | Storage bucket for generated files.                                       | `book-outputs`                         |
| `INPUT_EXCEL_PATH`          | Workbook path used by `/workflow/import-excel`.                           | `inputs/book_generation_requests.xlsx` |
| `INPUT_EXCEL_MAX_BYTES`     | Maximum accepted workbook size.                                           | `5000000`                              |
| `OUTPUT_DIR`                | Local output directory for compiled manuscripts.                          | `outputs`                              |
| `DEFAULT_OUTPUT_FORMATS`    | Fallback output formats.                                                  | `docx,pdf,txt`                         |
| `SMTP_HOST`                 | SMTP host.                                                                | `smtp.gmail.com`                       |
| `SMTP_PORT`                 | SMTP port.                                                                | `587`                                  |
| `SMTP_USERNAME`             | SMTP username.                                                            | Optional                               |
| `SMTP_PASSWORD`             | SMTP password or app password.                                            | Optional                               |
| `SMTP_FROM_EMAIL`           | Sender address.                                                           | Optional                               |
| `SMTP_FROM_NAME`            | Sender display name.                                                      | `Book Generation Bot`                  |
| `EDITOR_NOTIFICATION_EMAIL` | Default notification recipient.                                           | Optional                               |
| `SMTP_USE_TLS`              | Enables STARTTLS.                                                         | `true`                                 |

## Database

`database/schema.sql` creates:

- `app_users`: API users with password hashes and login metadata.
- `books`: one workflow record per book request.
- `outline_versions`: generated outline history.
- `chapters`: current chapter content, summaries, notes, and status.
- `chapter_versions`: generated chapter history.
- `notifications`: sent or failed notification records.
- `outputs`: local and Supabase Storage paths for compiled files.

Important statuses:

- Book output: `paused`, `outline_ready`, `chapters_in_progress`, `ready_to_compile`, `compiled`, `error`.
- Chapter: `pending`, `generated`, `waiting_for_notes`, `approved`, `error`.
- Review fields: `yes`, `no`, `no_notes_needed`.

## Authentication

Public endpoints:

- `GET /health`
- `POST /auth/register`
- `POST /auth/login`

Protected endpoints:

- `GET /auth/me`
- All `/books` endpoints.
- All `/workflow` endpoints.

Create the first API user:

```json
POST /auth/register
{
  "email": "editor@example.com",
  "password": "replace-with-a-long-password",
  "full_name": "Editor",
  "registration_key": "<AUTH_REGISTRATION_KEY>"
}
```

Sign in:

```json
POST /auth/login
{
  "email": "editor@example.com",
  "password": "replace-with-a-long-password"
}
```

Use the returned access token:

```text
Authorization: Bearer <access_token>
```

## API Reference

### Health

- `GET /health`

### Auth

- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`

### Books

- `POST /books`: Create a book workflow record.
- `GET /books?limit=25`: List recent books.
- `GET /books/{book_id}`: Fetch one book workflow record.

Example book creation:

```json
POST /books
{
  "title": "Practical AI Automation for Small Businesses",
  "notes_on_outline_before": "Create a practical, non-technical business book.",
  "requested_output_formats": ["docx", "pdf", "txt"],
  "editor_email": "editor@example.com",
  "research_mode": "web"
}
```

`research_mode` can be:

- `none`: prompt-only generation.
- `web`: enables OpenAI web search when global web search is enabled.
- `byod`: accepted by the schema, but no dedicated retrieval pipeline is implemented yet.

### Workflow

- `POST /workflow/import-excel`: Import book requests from the configured workbook.
- `POST /workflow/books/{book_id}/outline`: Generate or regenerate an outline.
- `PATCH /workflow/books/{book_id}/outline-review`: Store outline review and optionally regenerate.
- `POST /workflow/books/{book_id}/chapters`: Generate one chapter.
- `PATCH /workflow/books/{book_id}/chapters/{chapter_number}/review`: Store chapter review and optionally regenerate.
- `PATCH /workflow/books/{book_id}/final-review`: Store final manuscript review.
- `POST /workflow/books/{book_id}/compile`: Compile final draft outputs.

Generate a chapter:

```json
POST /workflow/books/{book_id}/chapters
{
  "chapter_number": 1,
  "chapter_title": "Getting Started With Automation"
}
```

Approve an outline:

```json
PATCH /workflow/books/{book_id}/outline-review
{
  "status_outline_notes": "no_notes_needed",
  "notes_on_outline_after": null,
  "regenerate": false
}
```

Regenerate an outline with notes:

```json
PATCH /workflow/books/{book_id}/outline-review
{
  "status_outline_notes": "yes",
  "notes_on_outline_after": "Make the outline more practical and less technical.",
  "regenerate": true
}
```

Approve a chapter:

```json
PATCH /workflow/books/{book_id}/chapters/1/review
{
  "chapter_notes_status": "no_notes_needed",
  "chapter_notes": null,
  "regenerate": false
}
```

Approve final compilation:

```json
PATCH /workflow/books/{book_id}/final-review
{
  "final_review_notes_status": "no_notes_needed",
  "final_review_notes": null
}
```

## Excel Import

The import endpoint reads the workbook configured by `INPUT_EXCEL_PATH`. The workbook must contain a sheet named `Book Requests`.

Required columns:

- `title`
- `notes_on_outline_before`

Optional columns:

- `status_outline_notes`
- `notes_on_outline_after`
- `final_review_notes_status`
- `final_review_notes`
- `requested_output_formats`
- `editor_email`
- `research_mode`

`requested_output_formats` should be comma-separated, for example:

```text
docx,pdf,txt
```

Import is duplicate-safe. If an existing book has the same `title` and `notes_on_outline_before`, the row is skipped and returned with:

```text
import_status=skipped_existing
```

New rows are returned with:

```text
import_status=created
```

## Workflow Rules

- Outline generation requires `notes_on_outline_before`.
- Chapter generation requires a generated outline.
- Chapter generation uses summaries from previous chapters as continuity context.
- If chapter review status is `yes`, regeneration requires non-empty `chapter_notes`.
- Final compilation requires `final_review_notes_status=no_notes_needed` or non-empty `final_review_notes`.
- Generated outputs are written locally before upload.
- Supabase Storage uploads use the configured service-role key and private bucket.

## Outputs

Final drafts are generated under:

```text
outputs/<book-id>/
```

Supported output files:

- `final_draft.txt`
- `final_draft.docx`
- `final_draft.pdf`

Each generated file is uploaded to Supabase Storage at:

```text
<book-id>/<filename>
```

The `outputs` table records:

- `book_id`
- `format`
- `file_path`
- `storage_path`
- `created_at`

## Error Handling

Expected failures return structured JSON:

```json
{
  "error": {
    "code": "workflow_paused",
    "message": "Human-readable problem summary.",
    "details": {},
    "request_id": "..."
  }
}
```

Application logs include the same request ID plus operation context for Supabase, OpenAI, input files, notifications, and output generation.

Common causes:

- Missing bearer token on protected routes.
- Invalid `AUTH_REGISTRATION_KEY`.
- Supabase publishable key used instead of a service-role key.
- Missing `Book Requests` sheet or required Excel columns.
- Missing outline notes before outline generation.
- Missing final review approval before compilation.
- SMTP credentials missing while notifications are enabled.
- OpenAI model access or web search permission problems.

## Development Notes

- The app is instantiated in `app/main.py` through `create_app()`.
- Configuration is loaded from `.env` by `app/core/config.py`.
- Authentication uses app-managed users in `app_users`, not Supabase Auth.
- Passwords are hashed before storage.
- Protected routes depend on JWT bearer tokens through `get_current_user`.
- OpenAI calls are centralized in `app/services/ai/openai_responses.py`.
- Prompt construction lives in `app/services/ai/prompts.py`.
- Supabase access is centralized under `app/repositories/`.

## Quick Local Smoke Test

After setup, run:

```bash
uvicorn app.main:app --reload
```

Then verify:

```text
GET http://localhost:8000/health
GET http://localhost:8000/docs
```

For a full workflow, register a user, log in, create or import a book, generate an outline, approve review gates, generate chapters, approve final review, and call compile.
