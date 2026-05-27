import os
import sys
import json
import argparse
import uvicorn
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from signals.detector import IntentDetector
from utils.db import SignalDatabase
from utils.ingest import load_local_data, fetch_all_live_sources

# Initialize FastAPI App
app = FastAPI(title="Hiring Intent & Pain Detector API")
db = SignalDatabase("output/signals.db")
detector = IntentDetector()
console = Console()

_STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
_DASHBOARD_PATH = os.path.join(_STATIC_DIR, "dashboard.html")

# API Routes
@app.get("/", response_class=HTMLResponse)
async def dashboard():
    if os.path.isfile(_DASHBOARD_PATH):
        return FileResponse(_DASHBOARD_PATH, media_type="text/html")
    return HTMLResponse("<h1>Dashboard not found. Missing static/dashboard.html</h1>", status_code=500)


@app.get("/api/stats")
async def get_stats():
    """Overview counts for dashboard widgets (all persisted signals)."""
    try:
        all_signals = db.get_all_signals(min_score=40)
        high = sum(1 for s in all_signals if s.get("confidence_level") == "high")
        medium = sum(1 for s in all_signals if s.get("confidence_level") == "medium")
        weak = sum(1 for s in all_signals if s.get("confidence_level") == "weak")
        return JSONResponse(content={
            "high": high,
            "medium": medium,
            "weak": weak,
            "total": len(all_signals),
        })
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


@app.get("/api/signals")
async def get_signals(
    min_score: int = Query(40, description="Minimum signal score to fetch"),
    theme: str = Query(None, description="Filter by signal theme")
):
    try:
        signals = db.get_all_signals(min_score=min_score, theme=theme)
        return JSONResponse(content=signals)
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/clear")
async def clear_database_api():
    try:
        db.clear_database()
        write_signals_to_file()
        return JSONResponse(content={"status": "success", "message": "Database cleared"})
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})

@app.post("/api/analyze")
async def trigger_analysis(source: str = Query("data/sample_posts.json", description="Source to analyze: 'live' or local JSON path")):
    try:
        if source == "live":
            raw_docs = fetch_all_live_sources()
        else:
            raw_docs = load_local_data(source)
            
        new_signals = 0
        total_processed = len(raw_docs)
        
        for doc in raw_docs:
            for signal in detector.detect_signals(doc):
                if signal.get("signal_score", 0) >= 40 and db.save_signal(signal, doc.get("text", "")):
                    new_signals += 1

        # Write latest run to output/signals.json
        write_signals_to_file()
        
        return JSONResponse(content={
            "status": "success",
            "new_signals_count": new_signals,
            "total_processed": total_processed
        })
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


def write_signals_to_file(min_score: int = 40):
    """
    Export persisted signals to output/signals.json (intent signals only by default).
    """
    signals = db.get_all_signals(min_score=min_score)
    os.makedirs("output", exist_ok=True)
    with open("output/signals.json", "w", encoding="utf-8") as f:
        json.dump(signals, f, indent=2)


def lambda_analyze(event, context):
    """
    Serverless Framework entry point (run locally via `serverless invoke local`).
    Event JSON: {"source": "data/sample_posts.json"} or {"source": "live"}
    """
    event = event or {}
    source = event.get("source", "data/sample_posts.json")
    if source == "live":
        raw_docs = fetch_all_live_sources()
    else:
        raw_docs = load_local_data(source)

    new_signals = 0
    for doc in raw_docs:
        for signal in detector.detect_signals(doc):
            if signal.get("signal_score", 0) >= 40 and db.save_signal(signal, doc.get("text", "")):
                new_signals += 1

    write_signals_to_file()
    return {
        "statusCode": 200,
        "body": json.dumps({
            "status": "success",
            "source": source,
            "documents_processed": len(raw_docs),
            "new_signals_saved": new_signals,
            "output_file": "output/signals.json",
        }),
    }


def lambda_export(event, context):
    """Serverless entry point to refresh JSON export from SQLite."""
    write_signals_to_file()
    count = len(db.get_all_signals(min_score=0))
    return {
        "statusCode": 200,
        "body": json.dumps({
            "status": "success",
            "signals_exported": count,
            "output_file": "output/signals.json",
        }),
    }


# CLI Functions
def run_cli_analysis(source_arg: str):
    console.print(Panel("[bold blue]Hiring Pain & Intent Detector[/bold blue]\nStarting analysis pipeline...", title="Signal Analysis"))
    
    if source_arg == "live":
        console.print("[yellow]Ingesting from live feeds (RSS + Google News)...[/yellow]")
        raw_docs = fetch_all_live_sources()
    else:
        if not os.path.exists(source_arg):
            console.print(f"[red]Error: Local source file '{source_arg}' not found.[/red]")
            sys.exit(1)
        console.print(f"[yellow]Ingesting from local file: {source_arg}...[/yellow]")
        raw_docs = load_local_data(source_arg)
        
    console.print(f"Loaded [green]{len(raw_docs)}[/green] raw posts/articles.")
    
    new_signals = 0
    duplicate_signals = 0
    noise_signals = 0
    
    table = Table(title="Detected Hiring Pain Signals")
    table.add_column("Company", style="bold cyan")
    table.add_column("Author", style="magenta")
    table.add_column("Theme", style="green")
    table.add_column("Score", justify="right", style="yellow")
    table.add_column("Level", justify="center")
    table.add_column("Source", style="blue")
    
    for doc in raw_docs:
        detected = detector.detect_signals(doc)
        for sig in detected:
            score = sig["signal_score"]
            level = sig["confidence_level"]
            
            # Print colour-coded severity labels
            if level == "high":
                level_str = "[bold green]High Intent[/bold green]"
            elif level == "medium":
                level_str = "[bold yellow]Medium Intent[/bold yellow]"
            elif level == "weak":
                level_str = "[white]Weak Signal[/white]"
            else:
                level_str = "[dim red]Noise[/dim red]"
                noise_signals += 1
                
            # Filter noise out of active view unless verbose
            if score >= 40:
                # Save to DB
                saved = db.save_signal(sig, doc.get("text", ""))
                if saved:
                    new_signals += 1
                    table.add_row(
                        sig["company"],
                        f"{sig['author_name']}\n[dim]{sig['author_role']}[/dim]",
                        sig["signal_type"],
                        str(score),
                        level_str,
                        sig["source_type"]
                    )
                else:
                    duplicate_signals += 1
            else:
                # Still check if it was a duplicate if saved
                pass

    # Save outputs to JSON file
    write_signals_to_file()
    
    if new_signals > 0:
        console.print(table)
    else:
        console.print("[yellow]No new signals detected or all loaded signals were duplicates.[/yellow]")
        
    console.print(f"\n[bold green]Execution Metrics:[/bold green]")
    console.print(f" - Raw Items Processed: {len(raw_docs)}")
    console.print(f" - New Signals Saved: {new_signals}")
    console.print(f" - Duplicates Skipped: {duplicate_signals}")
    console.print(f" - Noise Signals Filtered (<40): {noise_signals}")
    console.print(f" - SQLite DB updated: [blue]output/signals.db[/blue]")
    console.print(f" - JSON Export updated: [blue]output/signals.json[/blue]")


def main():
    parser = argparse.ArgumentParser(description="Hiring Pain & Intent Detector CLI")
    subparsers = parser.add_subparsers(dest="command", help="Commands to execute")
    
    # Analyze command
    analyze_parser = subparsers.add_parser("analyze", help="Scan feeds or local files for hiring pain signals")
    analyze_parser.add_argument(
        "--source", 
        default="data/sample_posts.json",
        help="Data source. Use 'live' for RSS and Google News feeds, or specify a path to a JSON file (default: data/sample_posts.json)"
    )
    
    # Serve command
    subparsers.add_parser("serve", help="Start the FastAPI web server dashboard")
    
    # Clear command
    subparsers.add_parser("clear", help="Clear the SQLite database")

    args = parser.parse_args()
    
    if args.command == "analyze":
        run_cli_analysis(args.source)
    elif args.command == "serve":
        console.print("[bold green]Starting web dashboard server...[/bold green]")
        console.print("Navigate to http://localhost:8000 to view the interface.")
        uvicorn.run("handler:app", host="127.0.0.1", port=8000, reload=False)
    elif args.command == "clear":
        db.clear_database()
        console.print("[bold red]Database cleared successfully.[/bold red]")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
