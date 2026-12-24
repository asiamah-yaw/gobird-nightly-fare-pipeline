"""Every email the pipeline sends. They all go to Mailpit."""
import html
import os

from airflow.providers.smtp.hooks.smtp import SmtpHook

# What to look at first, for each step of the pipeline.
LOOK_FIRST = {
    "land": "Each file has its own step, so this one does not stop the other. Files we refused are in raw.landing_log. "
            "If the file is late, put it in the data folder and clear this task. "
            "If it is broken, ask the consolidator to send it again.",
    "check_file_names": "Rename the file to the agreed form, or take it out of the data folder. Then clear this task.",
    "check_freshness": "The consolidator may have sent nothing, or the same file again. Compare the file with "
                       "raw.landing_log, then call them.",
    "build_tables": "Start with the first line above. A failed test names the rule that broke. The rows behind it "
                    "are in mart.quarantine. Tables that depend on it still show the last good night.",
    "warnings": "The tables were built. Look at the first line above today, before it becomes a wrong number.",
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
    ti = context["ti"]
    send(f"FAILED: {ti.task_id}", str(context.get("exception") or "The task stopped without a message."),
         step="land" if ti.task_id.startswith("land_") else ti.task_id,
         run=f"{context['run_id']}, try {ti.try_number}", link=ti.log_url)
