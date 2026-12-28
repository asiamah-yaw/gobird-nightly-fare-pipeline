"""Every email the pipeline sends. They all go to Mailpit."""
import html
import os

from airflow.providers.smtp.hooks.smtp import SmtpHook
from airflow.sdk import get_current_context

# What to look at first, for each step of the pipeline.
LOOK_FIRST = {
    "land": "Each file has its own step, so this one does not stop the other. Files we refused are in raw.landing_log. "
            "If the file is late, put it in the data folder and clear this task. "
            "If it is broken or an old file again, ask the consolidator for the right one. "
            "If the columns changed, follow runbooks/changed_layout.md. For any other bad file, runbooks/junk_file.md.",
    "check_file_names": "Rename the file to the agreed form, or take it out of the data folder. Then clear this task.",
    "check_freshness": "The consolidator may have sent nothing, or the same file again. Compare the newest file in the data "
                       "folder with the one named above, then call them. Follow case 1 in runbooks/junk_file.md.",
    "build_tables": "Start with the first line above. A failed test names the rule that broke. The rows behind it "
                    "are in mart.quarantine. The morning page says which tables still show the last good night and which must not be used. "
                    "If the rule is fares_are_in_the_usual_range or quarantine_has_not_jumped, follow runbooks/junk_file.md.",
    "publish_docs": "The tables are fine and up to date. Only the lineage page is from the night before. Read the task log.",
    "retry": "Nothing yet. The step starts again by itself in a minute, and nothing half-done was saved. A second email comes "
             "if it fails for good. No second email and a green run in Airflow means it recovered. "
             "Follow runbooks/killed_run.md.",
    "scheduler_down": "Start it again with docker compose up -d. The tables still show the last good night. "
                      "Follow runbooks/killed_run.md.",
    "scheduler_back": "Open Airflow and see that last night's run turns green. Then follow the last part of runbooks/killed_run.md.",
    "warnings": "The tables were built. Look at the first line above today, before it becomes a wrong number. "
                "If the rule is days_are_not_cut_short, follow case 1 in runbooks/junk_file.md.",
}


def send(subject, problem, step, run="", link=""):
    text = "\n\n".join(filter(None, [
        f"What broke:\n{problem}",
        run and f"Which run:\n{run}",
        f"Look here first:\n{LOOK_FIRST[step]}",
        link and f"Task log:\n{link}",
    ]))
    with SmtpHook() as mail:
        mail.send_email_smtp(to=os.environ["ALERT_TO"], subject=f"[GoBird fares] {subject}",
                             html_content=f"<pre>{html.escape(text)}</pre>")


def task_failed(context):
    """Airflow calls this when a task has failed for good."""
    step = context["ti"].task_id
    _send_about(context, f"FAILED: {step}", _problem(context), "land" if step.startswith("land_") else step)


def task_will_retry(context):
    """Airflow calls this when a task broke off and will be tried again, also after the machine went down."""
    _send_about(context, f"Interrupted, trying again: {context['ti'].task_id}", _problem(context), "retry")


def step_warns(problem):
    """For a step that ended well and still found something. Works only inside a running task."""
    context = get_current_context()
    step = context["ti"].task_id
    _send_about(context, "Warning: check the data", problem, step if step == "check_freshness" else "warnings")


def _problem(context):
    return str(context.get("exception") or "The step was cut off without a message.")


def _send_about(context, subject, problem, step):
    ti = context["ti"]
    send(subject, problem, step, run=f"{context['run_id']}, try {ti.try_number}", link=ti.log_url)
