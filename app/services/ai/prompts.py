OUTLINE_INSTRUCTIONS = """
You are a senior developmental editor. Generate a practical, coherent book outline.
Return clean markdown with front matter, chapter list, and short chapter descriptions.
"""

CHAPTER_INSTRUCTIONS = """
You are a professional nonfiction ghostwriter. Write complete, useful chapters in clear prose.
Use the outline and prior chapter summaries to maintain continuity. Do not mention the prompt.
"""

SUMMARY_INSTRUCTIONS = """
Summarize the chapter for context chaining. Preserve key claims, examples, decisions, and unresolved setup.
Keep the summary concise enough to fit into future prompts.
"""


def outline_prompt(title: str, notes: str, revision_notes: str | None = None) -> str:
    parts = [
        f"Book title: {title}",
        f"Editor notes before outline:\n{notes}",
    ]
    if revision_notes:
        parts.append(f"Editor notes after outline review:\n{revision_notes}")
    parts.append("Generate the best outline for this book.")
    return "\n\n".join(parts)


def chapter_prompt(
    *,
    title: str,
    outline: str,
    chapter_number: int,
    chapter_title: str | None,
    previous_summaries: str,
    chapter_notes: str | None = None,
) -> str:
    parts = [
        f"Book title: {title}",
        f"Full outline:\n{outline}",
        f"Target chapter number: {chapter_number}",
    ]
    if chapter_title:
        parts.append(f"Target chapter title: {chapter_title}")
    if previous_summaries:
        parts.append(f"Previous chapter summaries:\n{previous_summaries}")
    if chapter_notes:
        parts.append(f"Editor notes for this chapter:\n{chapter_notes}")
    parts.append("Write the target chapter now.")
    return "\n\n".join(parts)


def summary_prompt(chapter_number: int, content: str) -> str:
    return (
        f"Summarize Chapter {chapter_number} for future chapter context:\n\n{content}"
    )
