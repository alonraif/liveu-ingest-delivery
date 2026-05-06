from __future__ import annotations

from rich.console import Console
import questionary

from .config import AppConfig, save_config


def run_config_wizard() -> AppConfig:
    console = Console()
    console.print("[bold]LiveU Ingest Delivery Configuration[/bold]")

    cfg = AppConfig(
        watch_path=questionary.text("Watch path", default="/storage/liveu/ingest/output").ask() or "/storage/liveu/ingest/output",
        work_path=questionary.text("Work path", default="/work").ask() or "/work",
        output_format=questionary.text("Output format", default="mp4").ask() or "mp4",
        filename_template=questionary.text("Filename template", default="{slugline}_{contentCreated}_{storyID}").ask()
        or "{slugline}_{contentCreated}_{storyID}",
        replace_spaces_with_underscores=bool(questionary.confirm("Replace spaces with underscores?", default=True).ask()),
        max_filename_length=int(questionary.text("Max filename length", default="180").ask() or "180"),
        copy_xml=bool(questionary.confirm("Copy and upload XML?", default=True).ask()),
        xml_output_extension=questionary.text("XML output extension", default="xml").ask() or "xml",
        stream_type_filter=questionary.select("Stream type filter", choices=["both", "live", "storeandforward"], default="both").ask() or "both",
        unknown_type_behavior=questionary.select("Unknown stream type behavior", choices=["skip", "fail"], default="skip").ask() or "skip",
        ftp_host=questionary.text("FTP host").ask() or "",
        ftp_port=int(questionary.text("FTP port", default="21").ask() or "21"),
        ftp_username=questionary.text("FTP username").ask() or "",
        ftp_password=questionary.password("FTP password or ${ENV_VAR}").ask() or "",
        ftp_remote_dir=questionary.text("FTP remote dir", default="/").ask() or "/",
        ftp_passive_mode=bool(questionary.confirm("FTP passive mode?", default=True).ask()),
        ftp_use_tls=bool(questionary.confirm("Use FTP TLS?", default=False).ask()),
        upload_retries=int(questionary.text("Upload retries", default="3").ask() or "3"),
        retry_backoff_seconds=int(questionary.text("Retry backoff seconds", default="5").ask() or "5"),
        polling_interval_seconds=int(questionary.text("Polling interval seconds", default="5").ask() or "5"),
        log_level=questionary.select("Log level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], default="INFO").ask() or "INFO",
    )

    save_config(cfg)
    console.print("[green]Saved /config/config.yaml[/green]")
    return cfg
