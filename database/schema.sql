create extension if not exists "pgcrypto";
create extension if not exists "citext";

create table if not exists public.app_users (
    id uuid primary key default gen_random_uuid(),
    email citext not null unique,
    password_hash text not null,
    full_name text,
    is_active boolean not null default true,
    last_login_at timestamptz,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.books (
    id uuid primary key default gen_random_uuid(),
    title text not null,
    notes_on_outline_before text,
    outline text,
    status_outline_notes text,
    notes_on_outline_after text,
    final_review_notes_status text,
    final_review_notes text,
    book_output_status text not null default 'paused',
    requested_output_formats text[] not null default array['docx', 'pdf', 'txt'],
    editor_email text,
    research_mode text not null default 'none',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.outline_versions (
    id uuid primary key default gen_random_uuid(),
    book_id uuid not null references public.books(id) on delete cascade,
    outline text not null,
    prompt_input jsonb not null default '{}'::jsonb,
    notes_used text,
    created_at timestamptz not null default now()
);

create table if not exists public.chapters (
    id uuid primary key default gen_random_uuid(),
    book_id uuid not null references public.books(id) on delete cascade,
    chapter_number integer not null,
    chapter_title text,
    content text,
    summary text,
    chapter_notes_status text,
    chapter_notes text,
    status text not null default 'pending',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique(book_id, chapter_number)
);

create table if not exists public.chapter_versions (
    id uuid primary key default gen_random_uuid(),
    chapter_id uuid not null references public.chapters(id) on delete cascade,
    content text not null,
    summary text,
    prompt_input jsonb not null default '{}'::jsonb,
    notes_used text,
    created_at timestamptz not null default now()
);

create table if not exists public.notifications (
    id uuid primary key default gen_random_uuid(),
    book_id uuid references public.books(id) on delete cascade,
    event_type text not null,
    destination text,
    status text not null default 'pending',
    error text,
    created_at timestamptz not null default now()
);

create table if not exists public.outputs (
    id uuid primary key default gen_random_uuid(),
    book_id uuid not null references public.books(id) on delete cascade,
    format text not null,
    file_path text not null,
    storage_path text,
    created_at timestamptz not null default now()
);

create index if not exists idx_books_output_status on public.books(book_output_status);
create index if not exists idx_chapters_book_number on public.chapters(book_id, chapter_number);
create index if not exists idx_app_users_email on public.app_users(email);

-- Supabase Storage bucket used by SUPABASE_STORAGE_BUCKET=book-outputs.
-- The backend uploads with the service role key, so this bucket can stay private.
insert into storage.buckets (id, name, public)
values ('book-outputs', 'book-outputs', false)
on conflict (id) do nothing;
